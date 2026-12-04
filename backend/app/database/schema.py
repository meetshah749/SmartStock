"""Legacy local database compatibility; use Alembic for deployments."""

from sqlalchemy import inspect

from app.database.base import Base
from app.database.session import async_engine


async def ensure_db_schema():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        profile_cols = {
            "phone_verified": "BOOLEAN DEFAULT FALSE",
            "date_of_birth": "VARCHAR(20)",
            "investment_horizon": "VARCHAR(50) DEFAULT '3-5 Years'",
            "risk_category": "VARCHAR(50) DEFAULT 'BALANCED'",
            "risk_score": "BIGINT DEFAULT 15",
            "investment_experience": "VARCHAR(50) DEFAULT 'INTERMEDIATE'",
            "investment_style": "VARCHAR(50) DEFAULT 'GROWTH'",
            "knowledge_level": "VARCHAR(50) DEFAULT 'INTERMEDIATE'",
            "investment_goals": "VARCHAR(255) DEFAULT 'Wealth Creation & Strategy Practice'",
            "preferred_sectors": "VARCHAR(255) DEFAULT 'Technology, Banking, Energy'",
            "expected_investment_range": "VARCHAR(50) DEFAULT '₹1L - ₹5L'",
            "max_drawdown_preference": "VARCHAR(50) DEFAULT '10% - 20%'",
        }
        onboarding_cols = {
            "date_of_birth": "VARCHAR(20)",
            "knowledge_level": "VARCHAR(50)",
            "investment_horizon": "VARCHAR(50)",
            "investment_style": "VARCHAR(50)",
            "preferred_sectors": "VARCHAR(255)",
            "expected_investment_range": "VARCHAR(50)",
            "max_drawdown_preference": "VARCHAR(50)",
            "calculated_risk_category": "VARCHAR(50) DEFAULT 'BALANCED'",
            "calculated_risk_score": "BIGINT DEFAULT 15",
        }

        # Inspect first: catching duplicate-column errors leaves PostgreSQL
        # transactions aborted and hides genuine migration failures.
        def existing_columns(sync_conn, table):
            return {column["name"] for column in inspect(sync_conn).get_columns(table)}

        for table, columns in (
            ("user_profiles", profile_cols),
            ("onboarding_answers", onboarding_cols),
            ("price_alerts", {"metric": "VARCHAR(30) NOT NULL DEFAULT 'price'"}),
        ):
            existing = await conn.run_sync(existing_columns, table)
            for column, definition in columns.items():
                if column not in existing:
                    await conn.exec_driver_sql(
                        f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                    )
