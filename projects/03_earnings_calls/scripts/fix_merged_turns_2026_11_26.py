"""One-off migration after the parser fix of 2026-11-26 (parse.turns_from_dom).

The old line-based parser missed 9 speaker headers (7 x Scott Russell in 2021Q3, Charles Brennan in
2023Q2, one operator interjection in 2024Q2). Turn numbers after those points shift, so passage ids
shift too. This script:
  1. maps every old passage to the new one with the same quarter, speaker, section and exact text,
     and rewrites the AI keys (batch_key, analyst/key, leak/key, validation_key) to the new ids;
  2. retires the 10 old passages whose text contained another speaker's words (passage_id -> 'retired:<old>');
  3. writes the 10 new passages to ai_io/batches/in_11.jsonl and the one newly found analyst question
     to ai_io/analyst/in_2.jsonl, for in-session AI labelling with the frozen prompts 02 and 04.
Run once, from the project root, right after `python run_pipeline.py --stage parse`.
"""
import json, sys, pathlib, pandas as pd

old_dir = pathlib.Path(sys.argv[1])          # folder with the pre-fix corpus_turns.csv / corpus_passages.csv
ot, op = pd.read_csv(old_dir / "corpus_turns.csv"), pd.read_csv(old_dir / "corpus_passages.csv")
nt, np_ = pd.read_csv("output/corpus_turns.csv"), pd.read_csv("output/corpus_passages.csv")

tk = lambda d: d.quarter + "|" + d.speaker_raw + "|" + d.text
turn_map = dict(zip(ot.turn_id, ot.assign(k=tk(ot)).k.map(dict(zip(tk(nt), nt.turn_id)))))
pk = lambda d: d.quarter + "|" + d.speaker + "|" + d.section + "|" + d.text
pas_map = dict(zip(op.passage_id, pk(op).map(dict(zip(pk(np_), np_.passage_id)))))
remap = lambda pid: pas_map.get(pid) if isinstance(pas_map.get(pid), str) else f"retired:{pid}"

# 1-2. passage-level keys
bk = pd.read_csv("ai_io/batch_key.csv"); bk["passage_id"] = bk.passage_id.map(remap)
lk = pd.read_csv("ai_io/leak/key.csv"); lk["passage_id"] = lk.passage_id.map(remap)
vk = pd.read_csv("ai_io/validation_key.csv"); vk["passage_id"] = vk.passage_id.map(remap)
ak = pd.read_csv("ai_io/analyst/key.csv"); ak["turn_id"] = ak.turn_id.map(lambda t: turn_map.get(t) or f"retired:{t}")
print("retired passages in batch_key:", bk.passage_id.str.startswith("retired:").sum(),
      "| leak:", lk.passage_id.str.startswith("retired:").sum(), "| validation:", vk.passage_id.str.startswith("retired:").sum(),
      "| analyst turns retired:", ak.turn_id.str.startswith("retired:").sum())

# 3. new passages -> in_11
known = set(bk.passage_id)
new = np_[~np_.passage_id.isin(known)].copy()
start = max(int(i[1:]) for i in bk.id if i.startswith("p")) + 1
new["id"] = [f"p{start + i:04d}" for i in range(len(new))]
turns = nt.set_index("turn_id")
with open("ai_io/batches/in_11.jsonl", "w") as f:
    for r in new.sample(frac=1, random_state=26).itertuples():
        rec = dict(id=r.id, role=r.role, section=r.section, text=r.text)
        if r.section == "qa" and isinstance(r.question_turn_id, str):
            rec["question"] = " ".join(turns.loc[r.question_turn_id, "text"].split()[:220])
        f.write(json.dumps(rec) + "\n")
bk = pd.concat([bk, new[["id", "passage_id"]].assign(dup_of="")], ignore_index=True)

# new analyst questions -> analyst/in_2
# only analyst turns that did not exist before (follow-up turns were left out by design in the original key)
newturns = nt[~tk(nt).isin(set(tk(ot)))]
miss = newturns[newturns.role == "analyst"].copy()
a0 = max(int(i[1:]) for i in ak.id) + 1
miss["id"] = [f"a{a0 + i:03d}" for i in range(len(miss))]
with open("ai_io/analyst/in_2.jsonl", "w") as f:
    for r in miss.itertuples(): f.write(json.dumps(dict(id=r.id, text=r.text)) + "\n")
ak = pd.concat([ak, miss[["id", "turn_id", "quarter", "call_date", "speaker", "words"]]], ignore_index=True)

bk.to_csv("ai_io/batch_key.csv", index=False); lk.to_csv("ai_io/leak/key.csv", index=False)
vk.to_csv("ai_io/validation_key.csv", index=False); ak.to_csv("ai_io/analyst/key.csv", index=False)
print(f"in_11.jsonl: {len(new)} passages ({new.id.iloc[0]}..{new.id.iloc[-1]}); analyst/in_2.jsonl: {len(miss)} questions {list(miss.turn_id)}")
