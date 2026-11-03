"""Export the FastAPI OpenAPI document without starting the server or database."""

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.main import create_app  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPOSITORY_ROOT / "frontend" / "openapi" / "openapi.json",
        help="Output path (default: frontend/openapi/openapi.json).",
    )
    args = parser.parse_args()

    output_path: Path = args.output
    if not output_path.is_absolute():
        output_path = (REPOSITORY_ROOT / output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    document = create_app().openapi()
    output_path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"OpenAPI exported to {output_path}")


if __name__ == "__main__":
    main()
