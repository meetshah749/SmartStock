"""Disposable API for browser acceptance tests; never uses the development database."""

import os
import secrets
import tempfile
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory(prefix="smartstock-browser-") as directory:
        database = (Path(directory) / "browser.db").as_posix()
        # Set before application imports: host settings and .env must not select
        # user data, external feeds, email delivery or model providers in tests.
        os.environ.update(
            DATABASE_URL=f"sqlite+aiosqlite:///{database}",
            DATABASE_URL_SYNC=f"sqlite:///{database}",
            SECRET_KEY=secrets.token_urlsafe(48),
            DEBUG="false",
            ENVIRONMENT="test",
            MARKET_DATA_PROVIDER="benchmark_fixture",
            SMTP_HOST="",
            AI_API_KEY="",
            PREDICTION_ARTIFACT_DIR="",
            FINBERT_MODEL_PATH="",
            FINBERT_PRIVATE_USE_APPROVED="false",
            BACKEND_CORS_ORIGINS='["http://127.0.0.1:3100"]',
        )
        import uvicorn

        uvicorn.run("app.main:app", host="127.0.0.1", port=8011, log_level="warning")


if __name__ == "__main__":
    main()
