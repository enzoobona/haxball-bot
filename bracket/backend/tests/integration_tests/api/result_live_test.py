import pytest

from bracket.database import database
from bracket.utils.dummy_records import DUMMY_TEAM1
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.groups_cup_test import (
    call,
    clear_tournament,
    matches_of,
    stages_of,
)
from tests.integration_tests.api.shared import SUCCESS_RESPONSE, send_auth_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import inserted_team


def result(score1: int, score2: int, stats: list[dict] | None = None) -> dict:
    return {
        "stage_item_input1_score": score1,
        "stage_item_input2_score": score2,
        "player_stats": stats or [],
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_manual_result_affects_cup_and_can_be_corrected(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament_id = auth_context.tournament.id
    team = DUMMY_TEAM1.model_copy(update={"tournament_id": tournament_id})
    async with (
        inserted_team(team) as t1,
        inserted_team(team) as t2,
        inserted_team(team) as t3,
        inserted_team(team) as t4,
    ):
        body = {
            "group_count": 2,
            "qualifiers_per_group": 2,
            "best_thirds": 0,
            "team_ids": [t1.id, t2.id, t3.id, t4.id],
        }

        async def put(match_id: int, payload: dict) -> dict:
            return await call(auth_context, HTTPMethod.PUT, f"matches/{match_id}/result", payload)

        async def reset(match_id: int) -> dict:
            return await call(auth_context, HTTPMethod.POST, f"matches/{match_id}/reset")

        async def cup_rounds() -> list:
            _, cup = await stages_of(auth_context)
            rounds = cup["stage_items"][0]["rounds"]
            return sorted(rounds, key=lambda r: -len(r["matches"]))

        try:
            assert await call(auth_context, HTTPMethod.POST, "groups_cup", body) == SUCCESS_RESPONSE
            groups, _ = await stages_of(auth_context)
            for match in matches_of(groups):
                assert await put(match["id"], result(2, 0)) == SUCCESS_RESPONSE
            await call(auth_context, HTTPMethod.POST, "groups_cup/advance")

            semis, final_round = await cup_rounds()
            semi1, semi2 = semis["matches"]
            final_id = final_round["matches"][0]["id"]
            # En una llave no hay empate.
            assert "detail" in await put(semi1["id"], result(1, 1))

            assert (
                await call(
                    auth_context, HTTPMethod.POST, "players", {"name": "Nueve", "active": True}
                )
                == SUCCESS_RESPONSE
            )
            player_id = await database.fetch_val(
                "SELECT id FROM players WHERE name = 'Nueve'", values={}
            )
            team1_id = next(
                i["team_id"]
                for i in (await stages_of(auth_context))[1]["stage_items"][0]["inputs"]
                if i["id"] == semi1["stage_item_input1_id"]
            )
            stats = [{"player_id": player_id, "team_id": team1_id, "goals": 2, "assists": 0}]
            # No puede haber más goles de jugadores que del equipo.
            assert "detail" in await put(semi1["id"], result(1, 0, stats))
            assert await put(semi1["id"], result(3, 0, stats)) == SUCCESS_RESPONSE
            # Corregirlo reemplaza, no suma.
            assert await put(semi1["id"], result(2, 0, stats)) == SUCCESS_RESPONSE
            goals = "SELECT goals FROM players WHERE id = :id"
            assert await database.fetch_val(goals, values={"id": player_id}) == 2

            final = (await cup_rounds())[1]["matches"][0]
            assert final["stage_item_input1_id"] == semi1["stage_item_input1_id"]

            # Anular saca de la final al que había avanzado.
            assert await reset(semi1["id"]) == SUCCESS_RESPONSE
            assert await database.fetch_val(goals, values={"id": player_id}) == 0
            final = (await cup_rounds())[1]["matches"][0]
            assert final["stage_item_input1_id"] is None

            assert await put(semi1["id"], result(2, 0)) == SUCCESS_RESPONSE
            assert await put(semi2["id"], result(0, 1)) == SUCCESS_RESPONSE
            assert await put(final_id, result(1, 0)) == SUCCESS_RESPONSE
            champion = (await call(auth_context, HTTPMethod.GET, "result"))["data"]["champion"]
            assert champion["id"] == team1_id

            # Con la final jugada no se puede cambiar quién ganó la semi.
            assert "detail" in await put(semi1["id"], result(0, 2))
            assert "detail" in await reset(semi1["id"])
        finally:
            await database.execute("DELETE FROM players WHERE name = 'Nueve'")
            await clear_tournament()


@pytest.mark.asyncio(loop_scope="session")
async def test_live_match(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament_id = auth_context.tournament.id
    team = DUMMY_TEAM1.model_copy(update={"tournament_id": tournament_id})

    async def live() -> list:
        data = (await send_auth_request(HTTPMethod.GET, "live", auth_context))["data"]
        return [m for m in data if m["tournament_id"] == tournament_id]

    async with (
        inserted_team(team) as t1,
        inserted_team(team) as t2,
        inserted_team(team) as t3,
        inserted_team(team) as t4,
    ):
        body = {
            "group_count": 2,
            "qualifiers_per_group": 1,
            "best_thirds": 0,
            "team_ids": [t1.id, t2.id, t3.id, t4.id],
        }
        where = {"id": tournament_id}
        try:
            await database.execute(
                "UPDATE tournaments SET dashboard_public = TRUE, "
                "dashboard_endpoint = 'vivo-test' WHERE id = :id",
                values=where,
            )
            await call(auth_context, HTTPMethod.POST, "groups_cup", body)
            groups, _ = await stages_of(auth_context)
            match_id = matches_of(groups)[0]["id"]
            state = {
                "score1": 1,
                "score2": 0,
                "phase": "FIRST_HALF",
                "clock_seconds": 12,
                "half_seconds": 180,
                "running": True,
            }
            url = f"matches/{match_id}/live"
            assert await call(auth_context, HTTPMethod.PUT, url, state) == SUCCESS_RESPONSE
            [match] = await live()
            assert (match["score1"], match["phase"]) == (1, "FIRST_HALF")
            assert match["clock_seconds"] >= 12

            # Sin noticias del bot deja de estar en vivo.
            await database.execute(
                "UPDATE match_live SET updated_at = NOW() - INTERVAL '1 minute'"
            )
            assert await live() == []

            await call(auth_context, HTTPMethod.PUT, url, state)
            assert await call(auth_context, HTTPMethod.DELETE, url) == SUCCESS_RESPONSE
            assert await live() == []

            # Al cargarse el resultado desaparece del vivo.
            await call(auth_context, HTTPMethod.PUT, url, state)
            await call(auth_context, HTTPMethod.PUT, f"matches/{match_id}/result", result(1, 0))
            assert await live() == []
            assert "detail" in await call(auth_context, HTTPMethod.PUT, url, state)
        finally:
            await database.execute(
                "UPDATE tournaments SET dashboard_public = :public, "
                "dashboard_endpoint = :endpoint WHERE id = :id",
                values={
                    **where,
                    "public": auth_context.tournament.dashboard_public,
                    "endpoint": auth_context.tournament.dashboard_endpoint,
                },
            )
            await clear_tournament()
