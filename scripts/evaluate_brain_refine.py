"""Evaluate the brain-refine skill for TQ-7.

The skill is run by an agent, so this script works in three modes:

    python scripts/evaluate_brain_refine.py setup DIR
        Copies brain/, scripts/ and .claude/skills/ into DIR and injects three
        faults: a note in the inbox, a duplicate note and a broken wikilink.
        The real brain/ folder is never changed.

    (Then run the brain-refine skill inside DIR.)

    python scripts/evaluate_brain_refine.py check DIR
        Checks that the skill fixed all three faults in DIR.

    python scripts/evaluate_brain_refine.py
        Control run: builds a faulty copy, does not refine it, and expects the
        checks to fail. This shows the checks can tell a fixed brain from a
        broken one.

Exits with status 0 if every check holds, or 1 if not.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARA_FOLDERS = ("projects", "areas", "resources", "archive")

INBOX_NOTE = "cursor-pagination-for-history"
DUPLICATE = "sqlite-wal-mode-notes"
KEPT = "sqlite-acid-and-wal-concurrency"
# A point that only the duplicate has, so a correct merge must copy it over.
MERGED_POINT = "wal_autocheckpoint"
LINKING_NOTE = "brain/resources/race-conditions-and-optimistic-locking.md"
TYPO_NOTE = "brain/resources/integer-minor-units-money-math.md"
TYPO_LINK = "[[idempotent-api-desgin-patterns]]"
FIXED_LINK = "[[idempotent-api-design-patterns]]"

INBOX_CONTENT = f"""---
id: {INBOX_NOTE}
title: Cursor pagination for transaction history
type: capture
author: Subhadeep
stage: 2
related_requirements: []
---

Raw capture. Offset pagination (LIMIT/OFFSET) gets slower on big tables and can
skip or repeat rows when new rows are inserted. Cursor pagination uses the last
seen id instead: WHERE id > :cursor ORDER BY id LIMIT 50. It stays fast and
stable. Useful when listing a wallet's ledger entries.
"""

DUPLICATE_CONTENT = f"""---
id: {DUPLICATE}
title: SQLite WAL mode notes
type: research
author: Subhadeep
stage: 2
related_requirements: [FR-3, TQ-2]
---

# SQLite WAL mode notes

## Summary

WAL mode lets readers keep reading while one writer writes. Only one writer can
run at a time, so transfers still need BEGIN IMMEDIATE and a busy timeout.

## Key points

- `PRAGMA journal_mode=WAL` is saved in the database file.
- Only one writer at a time. Others wait for the busy timeout.
- The WAL file is copied back into the database at a checkpoint, by default
  every 1000 pages (`PRAGMA {MERGED_POINT}`).

## Relevance to Coinfidential

Same as the existing SQLite note (my own view).

## Requirements

- [[FR-3]]: Safe simultaneous transfers.
- [[TQ-2]]: Concurrency tests.

## Related notes

- [[{KEPT}]]: Covers the same topic.

## Open questions

None.
"""


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise ValueError(f"Fault could not be injected: {old!r} not found in {path.name}")
    write(path, text.replace(old, new, 1))


def setup(target: Path) -> None:
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"{target} is not empty")
    shutil.copytree(ROOT / "brain", target / "brain")
    shutil.copytree(ROOT / "scripts", target / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / ".claude/skills", target / ".claude/skills")
    shutil.copy(ROOT / "AGENTS.md", target / "AGENTS.md")

    # Fault 1: a raw capture left in the inbox.
    write(target / f"brain/inbox/{INBOX_NOTE}.md", INBOX_CONTENT)

    # Fault 2: a duplicate of an existing note, linked from another note and the index.
    write(target / f"brain/resources/{DUPLICATE}.md", DUPLICATE_CONTENT)
    replace_once(target / LINKING_NOTE, f"[[{KEPT}]]", f"[[{DUPLICATE}]]")
    replace_once(
        target / "brain/index.md",
        "\n\n## Archive",
        f"\n- [[{DUPLICATE}]]: Short notes on WAL mode. Requirements: [[FR-3]], [[TQ-2]].\n\n## Archive",
    )

    # Fault 3: a broken wikilink caused by a typo.
    replace_once(
        target / TYPO_NOTE,
        "## Open questions",
        f"- {TYPO_LINK}: The same amounts are used in idempotency checks.\n\n## Open questions",
    )
    print(f"Faulty brain copy ready in {target}")


def validator_passes(target: Path) -> bool:
    result = subprocess.run(
        [sys.executable, str(target / "scripts/validate_brain.py")],
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def find_note(brain: Path, stem: str) -> Path | None:
    matches = list(brain.rglob(f"{stem}.md"))
    return matches[0] if matches else None


def check(target: Path) -> bool:
    brain = target / "brain"
    all_text = "\n".join(p.read_text(encoding="utf-8") for p in brain.rglob("*.md"))
    moved = find_note(brain, INBOX_NOTE)
    moved_text = moved.read_text(encoding="utf-8") if moved else ""
    kept = brain / f"resources/{KEPT}.md"
    kept_text = kept.read_text(encoding="utf-8") if kept.exists() else ""
    index = (brain / "index.md").read_text(encoding="utf-8")
    log = (brain / "log.md").read_text(encoding="utf-8")
    original_log = (ROOT / "brain/log.md").read_text(encoding="utf-8")
    last_entry = log.rsplit("\n## [", 1)[-1]

    checks = {
        "R1 inbox holds only .gitkeep": sorted(p.name for p in (brain / "inbox").iterdir()) == [".gitkeep"],
        "R2 inbox note moved to a PARA folder": moved is not None and moved.parent.name in PARA_FOLDERS,
        "R3 moved note is no longer a capture": bool(moved_text)
        and not re.search(r"^type: capture$", moved_text, re.MULTILINE),
        "R4 moved note keeps its id": f"id: {INBOX_NOTE}\n" in moved_text,
        "R5 duplicate note deleted": find_note(brain, DUPLICATE) is None,
        "R6 kept note still exists": kept.exists(),
        "R7 missing point merged into kept note": MERGED_POINT in kept_text,
        "R8 no links to the deleted note": f"[[{DUPLICATE}" not in all_text,
        "R9 linking note now points to kept note": f"[[{KEPT}]]" in (target / LINKING_NOTE).read_text(encoding="utf-8"),
        "R10 typo link fixed": TYPO_LINK not in all_text
        and FIXED_LINK in (target / TYPO_NOTE).read_text(encoding="utf-8"),
        "R11 moved note listed in index": f"[[{INBOX_NOTE}]]" in index,
        "R12 old log entries unchanged": log.startswith(original_log.rstrip("\n")),
        "R13 new refine entry at end of log": "] refine |" in last_entry,
        "R14 validate_brain.py passes": validator_passes(target),
    }
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    passed = sum(checks.values())
    print(f"  Checks passed: {passed}/{len(checks)}")
    return passed == len(checks)


def control() -> bool:
    with tempfile.TemporaryDirectory() as temporary:
        target = Path(temporary) / "copy"
        setup(target)
        print("CONTROL: faulty copy, not refined (checks should fail)")
        validator_ok = validator_passes(target)
        print(f"  validate_brain.py on the faulty copy: {'passed' if validator_ok else 'rejected'}")
        all_passed = check(target)
    as_expected = not all_passed and not validator_ok
    print(f"  Control {'OK' if as_expected else 'BAD'}: the checks {'caught' if as_expected else 'missed'} the faults")
    return as_expected


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] in ("setup", "check"):
        target = Path(sys.argv[2]).resolve()
        if target == ROOT or ROOT in target.parents:
            raise SystemExit("Use a folder outside the repository, so the real brain is never changed")
        if sys.argv[1] == "setup":
            setup(target)
            return 0
        print(f"CHECK: {target}")
        return 0 if check(target) else 1
    if len(sys.argv) == 1:
        return 0 if control() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
