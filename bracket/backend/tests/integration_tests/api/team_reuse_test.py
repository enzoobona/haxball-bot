import pytest

from bracket.database import database
from bracket.schema import teams
from bracket.utils.dummy_records import DUMMY_TEAM1, DUMMY_TOURNAMENT
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.shared import SUCCESS_RESPONSE, send_tournament_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import (
    assert_row_count_and_clear,
    inserted_team,
    inserted_tournament,
)


@pytest.mark.asyncio(loop_scope="session")
async def test_reuse_teams_from_another_tournament(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    other = DUMMY_TOURNAMENT.model_copy(
        update={"club_id": auth_context.club.id, "dashboard_endpoint": "otro-torneo"}
    )
    async with inserted_tournament(other) as tournament:
        source = DUMMY_TEAM1.model_copy(
            update={"tournament_id": tournament.id, "shirt_color_1": "#FF0000"}
        )
        async with inserted_team(source) as team:
            listed = await send_tournament_request(
                HTTPMethod.GET, "reusable_teams", auth_context, {}
            )
            assert [t["id"] for t in listed["data"]] == [team.id]

            response = await send_tournament_request(
                HTTPMethod.POST, "reusable_teams", auth_context, json={"team_ids": [team.id]}
            )
            assert response == SUCCESS_RESPONSE

            copy = await database.fetch_one(
                teams.select().where(teams.c.tournament_id == auth_context.tournament.id)
            )
            assert copy is not None
            assert (copy["name"], copy["shirt_color_1"]) == ("Team 1", "#FF0000")

            listed = await send_tournament_request(
                HTTPMethod.GET, "reusable_teams", auth_context, {}
            )
            assert listed["data"] == []
            await assert_row_count_and_clear(teams, 2)
