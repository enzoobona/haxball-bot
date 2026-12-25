import pytest

from bracket.database import database
from bracket.schema import player_profiles
from bracket.sql.profiles import sql_create_profile
from bracket.utils.dummy_records import DUMMY_PLAYER1
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.shared import send_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import inserted_player


@pytest.mark.asyncio(loop_scope="session")
async def test_leaderboard_includes_archived_but_not_open_private_tournaments(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament_id = auth_context.tournament.id
    profile = await sql_create_profile(auth_context.user.id, "Goleadora")
    player = DUMMY_PLAYER1.model_copy(
        update={"tournament_id": tournament_id, "profile_id": profile.id}
    )

    async def set_tournament(status: str, public: bool) -> None:
        await database.execute(
            query="UPDATE tournaments SET status = :status, dashboard_public = :public "
            "WHERE id = :id",
            values={"status": status, "public": public, "id": tournament_id},
        )

    try:
        async with inserted_player(player) as row:
            await database.execute(
                query="UPDATE players SET wins = 2, draws = 1, goals = 5 WHERE id = :id",
                values={"id": row.id},
            )
            expected = {
                "profile_id": profile.id,
                "name": "Goleadora",
                "titles": 0,
                "played": 3,
                "wins": 2,
                "draws": 1,
                "losses": 0,
                "goals": 5,
                "assists": 0,
            }
            assert (await send_request(HTTPMethod.GET, "leaderboard"))["data"] == [expected]
            filtered = f"leaderboard?tournament_id={tournament_id}"
            assert (await send_request(HTTPMethod.GET, filtered))["data"] == [expected]

            await set_tournament("ARCHIVED", False)
            assert (await send_request(HTTPMethod.GET, "leaderboard"))["data"] == [expected]
            options = await send_request(HTTPMethod.GET, "leaderboard/tournaments")
            assert [option["id"] for option in options["data"]] == [tournament_id]

            await set_tournament("OPEN", False)
            assert (await send_request(HTTPMethod.GET, "leaderboard"))["data"] == []
            assert (await send_request(HTTPMethod.GET, filtered))["data"] == []
    finally:
        await set_tournament("OPEN", True)
        await database.execute(
            query=player_profiles.delete().where(player_profiles.c.id == profile.id)
        )
