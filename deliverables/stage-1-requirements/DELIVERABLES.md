# Stage 1: Requirements

What the course asked for in Stage 1, and where it is in this folder.

| Requirement | File |
| --- | --- |
| SRS with functional (FR), non-functional (NFR) and skill (SK) requirements (SE-1) | `docs/SRS.md`, with its diagrams in `docs/diagrams/` |
| SRS as a PDF | Made with `python scripts/generate_srs_pdf.py` from the repo root. PDFs are not stored in Git. |
| Brain set up as an Obsidian vault (PARA, index, log) | `brain/`, with `brain/index.md` and `brain/log.md` |
| At least 10 research notes added with `brain-ingest` | `brain/resources/` (11 notes) |
| `brain-ingest` skill and its evaluation | `skills/brain/brain-ingest/SKILL.md`, `scripts/evaluate_brain_ingest.py` |
| `AGENTS.md` (SB-4) | `AGENTS.md` |
| Repository and CI skeleton | `README.md`, `requirements.txt`, `pytest.ini`, `.github/workflows/ci.yml`, `app/main.py` (the `/health` endpoint) |
| CI checks for skills, brain and secrets | `scripts/validate_skills.py`, `scripts/validate_brain.py`, `scripts/scan_secrets.py` |
| Stage 1 review note (SB-2) | `brain/areas/stage1-review-retrospective.md` |
| Stage 1 AI session note | `brain/areas/stage1-ai-session-setup.md` |
| Test that keeps the SRS consistent | `tests/test_srs.py` |
