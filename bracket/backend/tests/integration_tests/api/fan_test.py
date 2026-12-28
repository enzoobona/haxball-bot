import pytest

from bracket.database import database
from bracket.logic.prode import prediction_points
from bracket.utils.dummy_records import DUMMY_TEAM1
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.groups_cup_test import (
    call,
    clear_tournament,
    load_result,
    matches_of,
    stages_of,
)
from tests.integration_tests.api.shared import SUCCESS_RESPONSE, send_auth_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import inserted_team


def test_prediction_points() -> None:
    assert prediction_points(2, 1, 2, 1) == 3
    assert prediction_points(3, 0, 1, 0) == 1
    assert prediction_points(1, 1, 2, 2) == 1
    assert prediction_points(0, 1, 1, 0) == 0


@pytest.mark.asyncio(loop_scope="session")
async def test_prode_and_mvp(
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
            "qualifiers_per_group": 1,
            "best_thirds": 0,
            "team_ids": [t1.id, t2.id, t3.id, t4.id],
        }
        try:
            assert await call(auth_context, HTTPMethod.POST, "groups_cup", body) == SUCCESS_RESPONSE
            # Sin hora programada el prode sigue abierto, sin importar cuándo corra el test.
            await database.execute("UPDATE matches SET start_time = NULL")
            groups, _ = await stages_of(auth_context)
            first, second = matches_of(groups)[:2]

            async def predict(match_id: int, score1: int, score2: int) -> dict:
                return await call(
                    auth_context,
                    HTTPMethod.PUT,
                    f"matches/{match_id}/prediction",
                    {"score1": score1, "score2": score2},
                )

            assert await predict(first["id"], 1, 0) == SUCCESS_RESPONSE
            assert await predict(first["id"], 2, 0) == SUCCESS_RESPONSE
            assert await predict(second["id"], 0, 0) == SUCCESS_RESPONSE

            # El bot cierra el prode al arrancar el partido.
            closed = await call(auth_context, HTTPMethod.POST, f"matches/{second['id']}/prode/close")
            assert closed == SUCCESS_RESPONSE
            assert "detail" in await predict(second["id"], 1, 1)

            await load_result(auth_context, first, 2, 0)
            assert "detail" in await predict(first["id"], 5, 0)

            prode = (await call(auth_context, HTTPMethod.GET, "prode"))["data"]
            [row] = prode["ranking"]
            assert (row["points"], row["exact"], row["predictions"], row["is_me"]) == (
                3,
                1,
                2,
                True,
            )

            # Figura: los dos equipos de prueba no tienen jugadores; se agrega uno.
            assert (
                await call(
                    auth_context,
                    HTTPMethod.POST,
                    "players",
                    {"name": "Figura", "active": True},
                )
                == SUCCESS_RESPONSE
            )
            player_id = await database.fetch_val(
                "SELECT id FROM players WHERE name = 'Figura'", values={}
            )
            inputs = {
                i["id"]: i["team_id"]
                for item in groups["stage_items"]
                for i in item["inputs"]
            }
            await database.execute(
                "INSERT INTO players_x_teams (player_id, team_id) VALUES (:p, :t)",
                values={"p": player_id, "t": inputs[first["stage_item_input1_id"]]},
            )

            [mvp] = (await call(auth_context, HTTPMethod.GET, "mvp"))["data"]
            assert mvp["open"] and [c["player_id"] for c in mvp["candidates"]] == [player_id]

            url = f"matches/{first['id']}/mvp_vote"
            vote = {"player_id": player_id}
            assert await call(auth_context, HTTPMethod.PUT, url, vote) == SUCCESS_RESPONSE
            assert await call(auth_context, HTTPMethod.PUT, url, vote) == SUCCESS_RESPONSE
            room_vote = {"auth": "auth-de-un-anonimo", "player_id": player_id}
            assert (
                await call(auth_context, HTTPMethod.POST, f"{url}/bot", room_vote)
                == SUCCESS_RESPONSE
            )
            [mvp] = (await call(auth_context, HTTPMethod.GET, "mvp"))["data"]
            assert (mvp["total_votes"], mvp["my_player_id"]) == (2, player_id)

            assert "detail" in await call(
                auth_context, HTTPMethod.PUT, url, {"player_id": player_id + 999}
            )
        finally:
            await database.execute("DELETE FROM players WHERE name = 'Figura'")
            await clear_tournament()


@pytest.mark.asyncio(loop_scope="session")
async def test_signups(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament_id = auth_context.tournament.id
    where = {"id": tournament_id}
    await database.execute(
        "UPDATE tournaments SET start_time = NOW() + INTERVAL '2 days', dashboard_public = TRUE, "
        "dashboard_endpoint = 'estreno-test' WHERE id = :id",
        values=where,
    )
    try:
        assert "detail" in await call(auth_context, HTTPMethod.POST, "signups")

        settings = {
            "signup_enabled": True,
            "signup_capacity": 1,
            "signup_closes_at": None,
            "announcement": "Arranca el sábado",
        }
        assert (
            await call(auth_context, HTTPMethod.PUT, "signup_settings", settings)
            == SUCCESS_RESPONSE
        )
        premieres = (await send_auth_request(HTTPMethod.GET, "premieres", auth_context))["data"]
        [premiere] = [p for p in premieres if p["tournament_id"] == tournament_id]
        assert premiere["signup_open"] and premiere["confirmed_count"] == 0

        # Sin jugador creado no se puede anotar.
        assert "detail" in await call(auth_context, HTTPMethod.POST, "signups")
        await send_auth_request(
            HTTPMethod.POST, "haxball/me/profile", auth_context, json={"name": "Anotado"}
        )

        signup = (await call(auth_context, HTTPMethod.POST, "signups"))["data"]
        assert (signup["name"], signup["status"]) == ("Anotado", "PENDING")

        updated = await call(
            auth_context, HTTPMethod.PUT, f"signups/{signup['id']}", {"status": "CONFIRMED"}
        )
        assert updated["data"]["status"] == "CONFIRMED"
        players = await database.fetch_val(
            "SELECT COUNT(*) FROM players WHERE tournament_id = :id AND name = 'Anotado'",
            values=where,
        )
        assert players == 1

        assert (await call(auth_context, HTTPMethod.DELETE, "signups/me")) == SUCCESS_RESPONSE
        assert (await call(auth_context, HTTPMethod.GET, "signups"))["data"] == []
    finally:
        await database.execute("DELETE FROM players WHERE tournament_id = :id", values=where)
        await database.execute(
            "DELETE FROM player_profiles WHERE user_id = :user_id",
            values={"user_id": auth_context.user.id},
        )
        await database.execute(
            "UPDATE tournaments SET signup_enabled = FALSE, signup_capacity = NULL, "
            "announcement = NULL, start_time = :start, dashboard_public = :public, "
            "dashboard_endpoint = :endpoint WHERE id = :id",
            values={
                **where,
                "start": auth_context.tournament.start_time,
                "public": auth_context.tournament.dashboard_public,
                "endpoint": auth_context.tournament.dashboard_endpoint,
            },
        )
