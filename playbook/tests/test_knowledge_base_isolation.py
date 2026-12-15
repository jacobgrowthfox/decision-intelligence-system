"""Guard for CLAUDE.md hard rule 1: no runtime code reads knowledge-base/.

The promotion gate (playbook/promote.py) is the single permitted exception.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE_DIRS = ["ingestion", "warehouse", "engine", "playbook", "agent", "delivery", "feedback", "evals", "infra"]
ALLOWED = {ROOT / "playbook" / "promote.py", Path(__file__).resolve()}
MARKERS = ("knowledge-base", "knowledge_base")


def test_no_code_references_knowledge_base():
    offenders = []
    for folder in CODE_DIRS:
        for path in (ROOT / folder).rglob("*.py"):
            if path.resolve() in ALLOWED:
                continue
            text = path.read_text(encoding="utf-8")
            if any(marker in text for marker in MARKERS):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == [], f"code references knowledge-base/: {offenders}"
