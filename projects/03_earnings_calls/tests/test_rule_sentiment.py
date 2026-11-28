"""Anchor examples from the PART A brief: the rule engine must reproduce every one of them."""
import pytest
from earnings.rule_sentiment import score_sentence

ANCHORS = [
    ("Again, no customer, no partner needs to worry.", {"worry": (-1, 1, "Negation scope")}),
    ("We don't see any deterioration in credit quality.", {"deterioration": (-1, 1, "Negation scope")}),
    ("There is no doubt that demand remains strong.", {"doubt": (-1, 0, "Fixed expression"), "strong": (1, 1, None)}),
    ("We are not satisfied with the margin development.", {"satisfied": (1, -1, "Negation scope")}),
    ("We were able to reduce the losses significantly.", {"losses": (-1, 1, "Diminisher")}),
    ("The headwinds from energy prices have eased.", {"headwinds": (-1, 1, "Diminisher")}),
    ("Results were better than we feared.", {"feared": (-1, 1, "Comparison")}),
    ("Despite a challenging market, we delivered record margins.", {"challenging": (-1, 0, "Concession"), "record": (1, 1, "Contrast")}),
    ("Some investors were concerned, but we are confident we will meet guidance.",
     {"concerned": (-1, 0, "Reported view"), "confident": (1, 1, "Contrast")}),
    ("This was not a bad quarter.", {"bad": (-1, 1, "Negation scope")}),
    ("No impairments this quarter.", {"impairments": (-1, 1, "Negation scope")}),
    ("This was not a strong quarter.", {"strong": (1, -1, "Negation scope")}),
    ("We saw weaker demand and a lower margin.", {"demand": (0, -1, "Diminisher"), "margin": (0, -1, "Diminisher")}),
    ("We expect higher defaults.", {"defaults": (-1, -1, "Intensifier")}),
    ("Our losses narrowed compared to last year.", {"losses": (-1, 1, "Diminisher")}),
    ("Cloud revenue came in below expectations.", {"expectations": (0, -1, "Comparison")}),
    ("If the recession deepens, we could see higher defaults.", {"recession": (-1, -1, "Hypothetical")}),
    ("Demand has never been stronger.", {"stronger": (1, 1, "Fixed expression")}),
    ("We recorded restructuring charges of EUR 2 billion.", {"restructuring": (-1, 0, "Fixed expression")}),
    ("That was a difficult period. It is behind us now.", {"difficult": (-1, 0, "Paragraph context")}),
]


def _row(text, word):
    first, nxt = (text.split(". ", 1) + [""])[:2]
    rows, _ = score_sentence(first if nxt else text, next_text=nxt)
    hit = [r for r in rows if r["Word"].lower() == word]
    assert hit, f"{word!r} not scored in {text!r}: {[r['Word'] for r in rows]}"
    return hit[0]


@pytest.mark.parametrize("text,expect", ANCHORS)
def test_anchor(text, expect):
    for word, (base, final, rule) in expect.items():
        r = _row(text, word)
        assert (r["Base score"], r["Final score"]) == (base, final), (word, r)
        if rule: assert rule in r["Context rule applied"], (word, r)


def test_courtesy_is_ignored():
    rows, log = score_sentence("Great question, thank you.")
    assert rows == [] and log and "great" in log[0]["words"]


def test_analyst_question_marked():
    rows, _ = score_sentence("Are you worried about weaker demand?", role="analyst")
    assert all("Question" in r["Context rule applied"] for r in rows)
