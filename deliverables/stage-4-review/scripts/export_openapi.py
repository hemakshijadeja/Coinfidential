"""Write the API's OpenAPI schema to docs/openapi.json (SE-7).

Usage (from the repo root):

    python scripts/export_openapi.py

Run it again whenever you change a route or a schema. tests/test_openapi.py
fails if docs/openapi.json no longer matches the app.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app

OUTPUT = ROOT / "docs" / "openapi.json"


def schema_text():
    """The schema as JSON text, the same way every time so the file only changes when the API does."""
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


def main():
    OUTPUT.write_text(schema_text(), encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
