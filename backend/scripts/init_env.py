"""Create missing local environment files without overwriting existing settings."""

import secrets
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]


def initialize() -> None:
    files = (
        (ROOT_DIR / ".env.example", ROOT_DIR / "backend/.env"),
        (ROOT_DIR / "frontend/.env.example", ROOT_DIR / "frontend/.env.local"),
    )
    for template, destination in files:
        content = template.read_text(encoding="utf-8")
        if destination.parent.name == "backend":
            content = content.replace("SECRET_KEY=\n", f"SECRET_KEY={secrets.token_urlsafe(48)}\n")
        try:
            with destination.open("x", encoding="utf-8") as handle:
                handle.write(content)
            destination.chmod(0o600)
            print(f"Created {destination.relative_to(ROOT_DIR)}; secret values are not printed.")
        except FileExistsError:
            print(f"Kept existing {destination.relative_to(ROOT_DIR)}.")


if __name__ == "__main__":
    initialize()
