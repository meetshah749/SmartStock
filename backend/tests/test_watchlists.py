"""Watchlist acceptance against isolated SQLite and labelled fixture metadata."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


async def register(client, email):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "FixturePassword123!",
            "full_name": "Fixture user",
            "terms_of_service": True,
            "privacy_policy": True,
            "risk_disclaimer": True,
        },
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.asyncio
async def test_watchlist_persistence_duplicates_isolation_and_deletion():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await register(client, "owner@example.com")
        other = await register(client, "other@example.com")
        root = "/api/v1/watchlists"
        response = await client.post(root, headers=owner, json={"name": " Research "})
        assert response.status_code == 201
        assert response.json()["name"] == "Research"
        path = f"{root}/{response.json()['id']}"
        assert (await client.get(root, headers=other)).json() == []
        for method, suffix, body in [
            ("GET", "", None),
            ("PATCH", "", {"name": "stolen"}),
            ("POST", "/items", {"symbol": "TCS"}),
            ("DELETE", "", None),
        ]:
            assert (
                await client.request(method, path + suffix, headers=other, json=body)
            ).status_code == 404
        assert (
            await client.post(root, headers=owner, json={"name": "Research"})
        ).status_code == 409
        for symbol in ["TCS", "TCS.NS"]:
            result = await client.post(path + "/items", headers=owner, json={"symbol": symbol})
            assert result.status_code == 200
            assert len(result.json()["items"]) == 1
        saved = (await client.get(path, headers=owner)).json()
        member = saved["items"][0]
        assert member["instrument"]["exchange"] == "NSE"
        assert member["instrument"]["id"] != "TCS"
        assert (
            await client.post(
                path + "/items", headers=owner, json={"symbol": "TCS.BO", "exchange": "NSE"}
            )
        ).status_code == 422
        member_path = f"{path}/items/{member['id']}"
        assert (await client.delete(member_path, headers=other)).status_code == 404
        assert (await client.patch(path, headers=owner, json={"name": "Reviewed"})).json()[
            "name"
        ] == "Reviewed"
        assert (await client.delete(member_path, headers=owner)).status_code == 204
        assert (await client.get(path, headers=owner)).json()["items"] == []
        assert (await client.delete(path, headers=owner)).status_code == 204
        assert (await client.get(path, headers=owner)).status_code == 404
