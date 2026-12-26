import pytest

from bracket.utils.dummy_records import DUMMY_TEAM1
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.groups_cup_test import (
    call,
    clear_tournament,
    load_result,
    matches_of,
    stages_of,
)
from tests.integration_tests.api.shared import SUCCESS_RESPONSE
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import inserted_team


@pytest.mark.asyncio(loop_scope="session")
async def test_champion_is_recorded_and_removed(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    team = DUMMY_TEAM1.model_copy(update={"tournament_id": auth_context.tournament.id})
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
            groups, _ = await stages_of(auth_context)
            for match in matches_of(groups):
                await load_result(auth_context, match, 2, 0)
            # Los grupos terminados no alcanzan: falta la final.
            assert (await call(auth_context, HTTPMethod.GET, "result"))["data"]["champion"] is None

            await call(auth_context, HTTPMethod.POST, "groups_cup/advance")
            _, cup = await stages_of(auth_context)
            [final] = matches_of(cup)
            inputs = {i["id"]: i["team_id"] for i in cup["stage_items"][0]["inputs"]}
            await load_result(auth_context, final, 0, 3)

            result = (await call(auth_context, HTTPMethod.GET, "result"))["data"]
            assert result["champion"]["id"] == inputs[final["stage_item_input2_id"]]
            assert result["runner_up"]["id"] == inputs[final["stage_item_input1_id"]]

            # Si se corrige la final a empate, deja de haber campeón.
            await load_result(auth_context, final, 1, 1)
            assert (await call(auth_context, HTTPMethod.GET, "result"))["data"]["champion"] is None
        finally:
            await clear_tournament()
