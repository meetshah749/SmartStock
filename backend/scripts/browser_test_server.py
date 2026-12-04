"""Disposable API for browser acceptance tests; never uses the development database."""

import argparse
import os
import secrets
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument(
        "--configured-research",
        action="store_true",
        help="Explicitly enable configured Groq/Marketaux/local FinBERT in the disposable workspace",
    )
    args = parser.parse_args()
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
            MARKET_DATA_USAGE="private",
            REDIS_URL="redis://127.0.0.1:1/0",
            SMTP_HOST="",
            AI_API_KEY="",
            MARKETAUX_API_KEY="",
            FMP_API_KEY="",
            FINBERT_EVALUATION_PATH="",
            PREDICTION_ARTIFACT_DIR="",
            FINBERT_MODEL_PATH="",
            FINBERT_PRIVATE_USE_APPROVED="false",
            BACKEND_CORS_ORIGINS='["http://127.0.0.1:3100"]',
        )
        if args.configured_research:
            # Keep disposable DB, fixture market prices and disabled SMTP/model
            # predictions. Read only the explicitly selected research settings.
            from dotenv import dotenv_values

            configured = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
            for key in [
                "AI_API_KEY",
                "AI_BASE_URL",
                "AI_MODEL",
                "MARKETAUX_API_KEY",
                "FINBERT_MODEL_PATH",
                "FINBERT_REVISION",
                "FINBERT_EVALUATION_PATH",
                "FINBERT_PRIVATE_USE_APPROVED",
            ]:
                if configured.get(key):
                    os.environ[key] = configured[key]
        import uvicorn

        uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
