"""Checks for scripts/validate_skills.py: skills/ and .claude/skills/ must match."""

from scripts import validate_skills


def make_skill(folder, name, body="Use it.\n"):
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: A test skill.\n---\n\n{body}", encoding="utf-8")
    return folder


def test_matching_copies_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_skills, "SKILLS_DIR", tmp_path / ".claude" / "skills")
    source = make_skill(tmp_path / "skills" / "brain" / "brain-query", "brain-query")
    copy = make_skill(tmp_path / ".claude" / "skills" / "brain-query", "brain-query")
    assert validate_skills.check_copies([source], [copy]) == []


def test_different_copy_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_skills, "SKILLS_DIR", tmp_path / ".claude" / "skills")
    source = make_skill(tmp_path / "skills" / "local-check", "local-check")
    copy = make_skill(tmp_path / ".claude" / "skills" / "local-check", "local-check", body="Old text.\n")
    errors = validate_skills.check_copies([source], [copy])
    assert errors == ["local-check: .claude/skills/ copy is different from skills/"]


def test_missing_and_extra_copies_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_skills, "SKILLS_DIR", tmp_path / ".claude" / "skills")
    source = make_skill(tmp_path / "skills" / "simulate-transfer", "simulate-transfer")
    extra = make_skill(tmp_path / ".claude" / "skills" / "old-skill", "old-skill")
    errors = validate_skills.check_copies([source], [extra])
    assert "simulate-transfer: .claude/skills/simulate-transfer/SKILL.md is missing" in errors
    assert "old-skill: is in .claude/skills/ but not in skills/" in errors


def test_real_repo_skills_are_valid_and_in_sync():
    assert validate_skills.main() == 0
