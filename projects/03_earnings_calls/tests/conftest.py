"""The earnings-call pipeline reads its YAML/CSV files relative to the project folder: run every test from there."""
import os
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _project_cwd(monkeypatch):
    monkeypatch.chdir(PROJECT)
