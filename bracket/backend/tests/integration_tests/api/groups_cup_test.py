from typing import Any

import pytest

from bracket.database import database
from bracket.schema import (
    matches,
    rounds,
    stage_item_inputs,
    stage_items,
    stages,
    tournament_results,
)
from bracket.utils.dummy_records import DUMMY_TEAM1
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.shared import SUCCESS_RESPONSE, send_tournament_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import inserted_team


async def call(
    auth: AuthContext, method: HTTPMethod, endpoint: str, json: dict[str, Any] | None = None
) -> Any:
    return await send_tournament_request(method, endpoint, auth, json=json)


async def stages_of(auth: AuthContext) -> list[Any]:
    return (await call(auth, HTTPMethod.GET, "stages"))["data"]


def matches_of(stage: Any) -> list[Any]:
    return [m for i in stage["stage_items"] for r in i["rounds"] for m in r["matches"]]


async def load_result(auth: AuthContext, match: Any, score1: int, score2: int) -> None:
    body = {
        "round_id": match["round_id"],
        "stage_item_input1_score": score1,
        "stage_item_input2_score": score2,
        "played": True,
    }
    assert await call(auth, HTTPMethod.PUT, f"matches/{match['id']}", body) == SUCCESS_RESPONSE


async def clear_tournament() -> None:
    for table in (tournament_results, matches, rounds, stage_item_inputs, stage_items, stages):
        await database.execute(table.delete())


@pytest.mark.asyncio(loop_scope="session")
async def test_groups_cup_with_best_third(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    team = DUMMY_TEAM1.model_copy(update={"tournament_id": auth_context.tournament.id})
    # 3 grupos de 3, pasan 1 por grupo y el mejor segundo: copa de 4.
    async with (
        inserted_team(team) as t1,
        inserted_team(team) as t2,
        inserted_team(team) as t3,
        inserted_team(team) as t4,
        inserted_team(team) as t5,
        inserted_team(team) as t6,
        inserted_team(team) as t7,
        inserted_team(team) as t8,
        inserted_team(team) as t9,
    ):
        ids = [t.id for t in (t1, t2, t3, t4, t5, t6, t7, t8, t9)]
        body = {"group_count": 3, "qualifiers_per_group": 1, "best_thirds": 1, "team_ids": ids}
        try:
            assert await call(auth_context, HTTPMethod.POST, "groups_cup", body) == SUCCESS_RESPONSE
            assert "detail" in await call(auth_context, HTTPMethod.POST, "groups_cup", body)

            early = await call(auth_context, HTTPMethod.POST, "groups_cup/advance")
            assert early["detail"] == "Faltan cargar 9 partidos de grupos"

            groups, cup = await stages_of(auth_context)
            assert groups["is_active"] and not cup["is_active"]
            # Incluye un 0-0, que solo cuenta porque se marca como jugado.
            for number, match in enumerate(matches_of(groups)):
                await load_result(auth_context, match, number % 4, 0)

            for _ in range(2):  # pasar, volver y pasar de nuevo
                response = await call(auth_context, HTTPMethod.POST, "groups_cup/advance")
                assert response == SUCCESS_RESPONSE, response
                groups, cup = await stages_of(auth_context)
                inputs = cup["stage_items"][0]["inputs"]
                winners = {
                    item["id"]: next(
                        i["team_id"]
                        for i in item["inputs"]
                        if i["id"] == item["standings"][0]["stage_item_input_id"]
                    )
                    for item in groups["stage_items"]
                }
                assert len({i["team_id"] for i in inputs}) == 4
                assert set(winners.values()) <= {i["team_id"] for i in inputs}
                for first, second in zip(inputs[::2], inputs[1::2]):
                    assert first["winner_from_stage_item_id"] != second["winner_from_stage_item_id"]

                semifinal = next(m for m in matches_of(cup) if m["stage_item_input1_id"])
                await load_result(auth_context, semifinal, 2, 1)
                status = await call(auth_context, HTTPMethod.GET, "groups_cup")
                assert status["data"]["advanced"]

                back = await call(
                    auth_context, HTTPMethod.POST, "stages/activate", {"direction": "previous"}
                )
                assert back == SUCCESS_RESPONSE, back
                _, cup = await stages_of(auth_context)
                assert not any(m["played"] for m in matches_of(cup))
                assert [i["team_id"] for i in cup["stage_items"][0]["inputs"]] == [None] * 4
                final = next(
                    m for m in matches_of(cup) if m["stage_item_input1_winner_from_match_id"]
                )
                assert final["stage_item_input1_id"] is None

            # El botón genérico de "siguiente fase" hace lo mismo.
            forward = await call(
                auth_context, HTTPMethod.POST, "stages/activate", {"direction": "next"}
            )
            assert forward == SUCCESS_RESPONSE, forward
            _, cup = await stages_of(auth_context)
            assert all(i["team_id"] for i in cup["stage_items"][0]["inputs"])
        finally:
            await clear_tournament()
