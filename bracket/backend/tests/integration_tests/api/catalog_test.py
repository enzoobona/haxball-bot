import pytest

from bracket.database import database
from bracket.schema import catalog_teams, teams
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.shared import (
    SUCCESS_RESPONSE,
    send_auth_request,
    send_tournament_request,
)
from tests.integration_tests.models import AuthContext


@pytest.mark.asyncio(loop_scope="session")
async def test_general_team_is_shared_with_a_tournament(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    body = {"name": "Boca", "kind": "CLUB", "emoji": None}
    try:
        created = await send_auth_request(HTTPMethod.POST, "catalog_teams", auth_context, json=body)
        assert "data" in created, created
        team_id = created["data"]["id"]
        repeated = await send_auth_request(
            HTTPMethod.POST, "catalog_teams", auth_context, json={**body, "name": "BOCA"}
        )
        assert "detail" in repeated

        selection = {"catalog_team_ids": [team_id]}
        for _ in range(2):  # sumarlo dos veces no lo duplica
            response = await send_tournament_request(
                HTTPMethod.POST, "catalog_teams", auth_context, json=selection
            )
            assert response == SUCCESS_RESPONSE
        [copy] = await database.fetch_all(teams.select())
        assert (copy["name"], copy["catalog_team_id"]) == ("Boca", team_id)

        await send_auth_request(
            HTTPMethod.PUT,
            f"catalog_teams/{team_id}",
            auth_context,
            json={**body, "name": "Boca Juniors"},
        )
        [copy] = await database.fetch_all(teams.select())
        assert copy["name"] == "Boca Juniors"

        deleted = await send_auth_request(
            HTTPMethod.DELETE, f"catalog_teams/{team_id}", auth_context
        )
        assert deleted == SUCCESS_RESPONSE
        [copy] = await database.fetch_all(teams.select())
        assert copy["catalog_team_id"] is None
    finally:
        await database.execute(teams.delete())
        await database.execute(catalog_teams.delete())
