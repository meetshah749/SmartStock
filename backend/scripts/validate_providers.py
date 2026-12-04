"""Opt-in bounded live probes. Reads ignored environment; emits no credential URLs."""

import argparse
import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

COMPANIES = {
    "RELIANCE": "Reliance Industries",
    "TCS": "Tata Consultancy Services",
    "INFY": "Infosys",
    "HDFCBANK": "HDFC Bank",
    "ICICIBANK": "ICICI Bank",
    "SBIN": "State Bank of India",
}
FMP_ENDPOINTS = [
    "profile",
    "income-statement",
    "balance-sheet-statement",
    "cash-flow-statement",
    "ratios",
    "earnings",
    "dividends",
    "splits",
    "shares-float",
    "institutional-ownership/latest",
    "historical-price-eod/full",
    "historical-price-eod/dividend-adjusted",
]


async def probe(output, providers=None):
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    env = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    secrets = [
        env.get(key) for key in ["AI_API_KEY", "MARKETAUX_API_KEY", "FMP_API_KEY"] if env.get(key)
    ]

    def clean(value):
        result = str(value)
        for secret in secrets:
            result = result.replace(secret, "[REDACTED]")
        return result[:350]

    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "scope": "bounded live endpoint probes; no intentional limit exhaustion",
        "results": [],
    }
    async with httpx.AsyncClient(timeout=25, follow_redirects=False) as client:

        async def call(provider, path, params=None, payload=None):
            if providers and provider not in providers:
                return None
            key = env.get(
                {"groq": "AI_API_KEY", "marketaux": "MARKETAUX_API_KEY", "fmp": "FMP_API_KEY"}[
                    provider
                ]
            )
            row = {"provider": provider, "endpoint": path, "query": params or {}}
            if not key:
                row["status"] = "UNCONFIGURED"
                report["results"].append(row)
                return None
            base = {
                "groq": "https://api.groq.com/openai/v1",
                "marketaux": "https://api.marketaux.com/v1",
                "fmp": "https://financialmodelingprep.com/stable",
            }[provider]
            query = dict(params or {})
            headers = {}
            if provider == "groq":
                headers["Authorization"] = f"Bearer {key}"
            else:
                query["api_token" if provider == "marketaux" else "apikey"] = key
            try:
                response = await client.request(
                    "POST" if payload else "GET",
                    base + "/" + path,
                    params=query,
                    headers=headers,
                    json=payload,
                )
                row["http_status"] = response.status_code
                row["limits"] = {
                    name: value
                    for name, value in response.headers.items()
                    if name.startswith("x-ratelimit") or name == "retry-after"
                }
                try:
                    data = response.json()
                except ValueError:
                    data = None
                items = (
                    data
                    if isinstance(data, list)
                    else data.get("data", [])
                    if isinstance(data, dict)
                    else []
                )
                row["returned"] = len(items) if isinstance(items, list) else None
                row["status"] = (
                    "ACCESSIBLE"
                    if response.is_success
                    else "RATE_LIMITED"
                    if response.status_code == 429
                    else "PLAN_RESTRICTED"
                    if response.status_code in [402, 403]
                    else "AUTH_REJECTED"
                    if response.status_code == 401
                    else "ENDPOINT_REJECTED"
                )
                if not response.is_success:
                    row["message"] = clean(json.dumps(data) if data is not None else response.text)
                elif items:
                    row["fields"] = list(items[0]) if isinstance(items[0], dict) else []
                    if provider == "marketaux":
                        row["samples"] = [
                            {
                                field: item.get(field)
                                for field in [
                                    "symbol",
                                    "name",
                                    "exchange",
                                    "country",
                                    "published_at",
                                    "source",
                                ]
                                if field in item
                            }
                            | (
                                {
                                    "entities": [
                                        {
                                            k: e.get(k)
                                            for k in [
                                                "symbol",
                                                "name",
                                                "exchange",
                                                "country",
                                                "sentiment_score",
                                            ]
                                        }
                                        for e in item.get("entities", [])
                                    ]
                                }
                                if "entities" in item
                                else {}
                            )
                            for item in items[:3]
                        ]
                        row["meta"] = data.get("meta")
                    elif provider == "fmp":
                        row["samples"] = [
                            {
                                k: item.get(k)
                                for k in [
                                    "symbol",
                                    "companyName",
                                    "exchange",
                                    "country",
                                    "date",
                                    "reportedCurrency",
                                    "acceptedDate",
                                ]
                                if k in item
                            }
                            for item in items[:2]
                        ]
                if provider == "groq" and path == "models" and isinstance(items, list):
                    row["requested_model_available"] = any(
                        item.get("id") == "openai/gpt-oss-20b" for item in items
                    )
                if provider == "groq" and payload and response.is_success:
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    try:
                        row["structured_response"] = json.loads(content)
                    except ValueError:
                        row["structured_response"] = "INVALID_JSON"
                report["results"].append(row)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(json.dumps(report, indent=2), encoding="utf-8")
                print(
                    f"{provider} {path} {row['query'].get('symbol', row['query'].get('search', ''))}: {row['status']} ({row.get('returned')})",
                    flush=True,
                )
                return data
            except httpx.HTTPError as exc:
                row.update(status="NETWORK_UNAVAILABLE", message=type(exc).__name__)
                report["results"].append(row)
                return None

        await call("groq", "models")
        await call(
            "groq",
            "chat/completions",
            payload={
                "model": "openai/gpt-oss-20b",
                "messages": [
                    {
                        "role": "system",
                        "content": "Return only the supplied source status; do not invent market data.",
                    },
                    {"role": "user", "content": "Source status is UNAVAILABLE."},
                ],
                "max_completion_tokens": 256,
                "temperature": 0,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "source_probe",
                        "strict": True,
                        "schema": {
                            "type": "object",
                            "properties": {"status": {"type": "string", "enum": ["UNAVAILABLE"]}},
                            "required": ["status"],
                            "additionalProperties": False,
                        },
                    },
                },
            },
        )
        # Six entity and six company-news probes stay below the published25/day free cap.
        for ticker, name in COMPANIES.items():
            await call("marketaux", "entity/search", {"search": name, "countries": "in"})
            await asyncio.sleep(0.5)
            await call(
                "marketaux",
                "news/all",
                {
                    "search": name,
                    "countries": "in",
                    "language": "en",
                    "limit": 3,
                    "filter_entities": "true",
                },
            )
            await asyncio.sleep(0.5)
        await call("marketaux", "news/all", {"countries": "in", "language": "en", "limit": 10})
        # A US control distinguishes a bad key from Indian/plan coverage restrictions.
        await call("fmp", "profile", {"symbol": "AAPL"})
        for ticker in COMPANIES:
            for endpoint in FMP_ENDPOINTS:
                params = {"symbol": ticker + ".NS"}
                if endpoint in [
                    "income-statement",
                    "balance-sheet-statement",
                    "cash-flow-statement",
                    "ratios",
                ]:
                    params.update(limit=2, period="annual")
                await call("fmp", endpoint, params)
                await asyncio.sleep(1)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Sanitized evidence: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("../tmp/provider-validation.json"))
    parser.add_argument("--provider", action="append", choices=["groq", "marketaux", "fmp"])
    args = parser.parse_args()
    asyncio.run(probe(args.output, args.provider))
