"""Export the FastAPI OpenAPI document without starting the server or database."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings  # noqa: E402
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

    deterministic_settings = Settings(
        project_name="Kvasa",
        environment="development",
        database_url=None,
        test_database_url=None,
        cors_origins=["http://localhost:5173"],
        supabase_url=None,
        groq_api_key=None,
    )
    document = create_app(deterministic_settings).openapi()
    output_path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    pnpm_bin = shutil.which("pnpm")
    if pnpm_bin:
        subprocess.run(
            [pnpm_bin, "prettier", "--write", str(output_path)],
            cwd=REPOSITORY_ROOT / "frontend",
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    print(f"OpenAPI exported to {output_path}")


if __name__ == "__main__":
    main()
