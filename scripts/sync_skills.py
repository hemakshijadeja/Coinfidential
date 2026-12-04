"""Copy every skill from skills/ into .claude/skills/.

skills/ is where the course wants our skills, so we edit them there.
Claude Code only finds skills in .claude/skills/, so this script copies them over.
Run it after you change a skill:

    python scripts/sync_skills.py

validate_skills.py fails if the two folders are different, so CI catches a missed sync.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "skills"
CLAUDE_DIR = ROOT / ".claude" / "skills"


def find_skills(folder: Path) -> list[Path]:
    """Every folder under skills/ that has a SKILL.md, such as skills/brain/brain-query."""
    if not folder.is_dir():
        return []
    return sorted(skill_file.parent for skill_file in folder.rglob("SKILL.md"))


def main() -> int:
    skills = find_skills(SOURCE_DIR)
    if not skills:
        print(f"FAIL: no skills found in {SOURCE_DIR}")
        return 1

    for skill_dir in skills:
        target = CLAUDE_DIR / skill_dir.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(skill_dir, target)
        print(f"copied {skill_dir.relative_to(ROOT).as_posix()} -> {target.relative_to(ROOT).as_posix()}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
