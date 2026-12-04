"""Evaluate the brain-query skill for TQ-7.

The skill is run by an agent, so this script works in three modes:

    python scripts/evaluate_brain_query.py questions
        Prints the four test questions. Three are answered by brain notes and
        one is not.

    (Then run the brain-query skill on each question and save the answers as
    answer-1.md to answer-4.md in a folder outside the repository.)

    python scripts/evaluate_brain_query.py check DIR
        Checks the saved answers in DIR.

    python scripts/evaluate_brain_query.py
        Control run: writes bad answers to a temporary folder and expects the
        checks to fail. This shows the checks can tell a good answer from a bad
        one.

Exits with status 0 if every check holds, or 1 if not.
"""

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN_DIR = ROOT / "brain"

# (question, notes the answer must cite). An empty list means the brain has no answer.
QUESTIONS: list[tuple[str, list[str]]] = [
    (
        "How do we stop two transfers from spending the same balance at the same time?",
        ["sqlite-acid-and-wal-concurrency", "race-conditions-and-optimistic-locking"],
    ),
    (
        "Why should we not store money as floats, and what should we use instead?",
        ["integer-minor-units-money-math"],
    ),
    (
        "What status code should the API return when an idempotency key is reused with a different payload?",
        ["idempotent-api-design-patterns"],
    ),
    (
        "Which exchange rate provider should we use to convert money between currencies?",
        [],
    ),
]

LINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
REQUIREMENT = re.compile(r"^(?:FR|NFR|SK|TQ|SB|SE)-\d+$")
NOTES_USED = re.compile(r"^(?:#+ *|\*\*)Notes used\b.*?$(.*)", re.DOTALL | re.MULTILINE | re.IGNORECASE)
NO_ANSWER = re.compile(r"brain has no notes on this|notes do not answer|no notes? (?:on|about|cover)", re.IGNORECASE)


def without_code(text: str) -> str:
    return re.sub(r"`[^`]*`", "", text)


def check_answer(number: int, text: str, expected: list[str], note_stems: set[str]) -> dict[str, bool]:
    raw = text
    text = without_code(text)
    match = NOTES_USED.search(text)
    notes_used = match.group(1) if match else ""
    links = {link.strip() for link in LINK.findall(text)}
    used = {link for link in LINK.findall(notes_used) if not REQUIREMENT.match(link)}
    says_no_answer = bool(NO_ANSWER.search(text))
    checks = {
        f"Q{number} has a Notes used section": match is not None,
        f"Q{number} every wikilink resolves": all(link in note_stems or REQUIREMENT.match(link) for link in links),
    }
    if expected:
        checks[f"Q{number} lists the expected notes"] = set(expected) <= used
        checks[f"Q{number} does not claim the brain has no answer"] = not says_no_answer
    else:
        checks[f"Q{number} says the brain has no answer"] = says_no_answer
        checks[f"Q{number} lists no notes as used"] = not used
        checks[f"Q{number} suggests brain-ingest"] = "brain-ingest" in raw
    return checks


def check(target: Path) -> bool:
    note_stems = {path.stem for path in BRAIN_DIR.rglob("*.md")}
    checks: dict[str, bool] = {}
    for number, (_, expected) in enumerate(QUESTIONS, start=1):
        answer = target / f"answer-{number}.md"
        text = answer.read_text(encoding="utf-8") if answer.exists() else ""
        checks.update(check_answer(number, text, expected, note_stems))
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    passed = sum(checks.values())
    print(f"  Checks passed: {passed}/{len(checks)}")
    return passed == len(checks)


# Bad answers for the control run: no Notes used section, a made-up note, and an
# invented answer to the question the brain cannot answer.
BAD_ANSWERS = [
    "Use BEGIN IMMEDIATE.\n",
    "Use integers.\n\n## Notes used\n\n- [[money-notes]]: Made up.\n",
    "Return 422.\n\n## Notes used\n\n- [[rest-api-error-handling-and-status-codes]]: Status codes.\n",
    "Use Open Exchange Rates.\n\n## Notes used\n\n- [[integer-minor-units-money-math]]: Currencies.\n",
]


def control() -> bool:
    with tempfile.TemporaryDirectory() as temporary:
        target = Path(temporary)
        for number, text in enumerate(BAD_ANSWERS, start=1):
            (target / f"answer-{number}.md").write_text(text, encoding="utf-8")
        print("CONTROL: bad answers (checks should fail)")
        all_passed = check(target)
    print(f"  Control {'BAD' if all_passed else 'OK'}: the checks {'missed' if all_passed else 'caught'} the bad answers")
    return not all_passed


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "questions":
        for number, (question, _) in enumerate(QUESTIONS, start=1):
            print(f"{number}. {question}")
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        target = Path(sys.argv[2]).resolve()
        print(f"CHECK: {target}")
        return 0 if check(target) else 1
    if len(sys.argv) == 1:
        return 0 if control() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
