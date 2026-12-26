from datetime import timedelta

import pytest
from heliclockter import datetime_utc

from bracket.database import database
from bracket.models.db.stage_item_inputs import StageItemInputInsertable
from bracket.schema import tournament_results
from bracket.utils.dummy_records import (
    DUMMY_COURT1,
    DUMMY_MATCH1,
    DUMMY_PLAYER1,
    DUMMY_ROUND1,
    DUMMY_STAGE1,
    DUMMY_STAGE_ITEM1,
    DUMMY_TEAM1,
    DUMMY_TEAM2,
)
from bracket.utils.http import HTTPMethod
from tests.integration_tests.api.shared import send_request
from tests.integration_tests.models import AuthContext
from tests.integration_tests.sql import (
    inserted_court,
    inserted_match,
    inserted_player,
    inserted_round,
    inserted_stage,
    inserted_stage_item,
    inserted_stage_item_input,
    inserted_team,
)


async def _set_tournament(tournament_id: int, start: datetime_utc, public: bool) -> None:
    await database.execute(
        query="UPDATE tournaments SET start_time = :start, dashboard_public = :public "
        "WHERE id = :id",
        values={"start": start, "public": public, "id": tournament_id},
    )


@pytest.mark.asyncio(loop_scope="session")
async def test_home_splits_premiere_and_current_and_hides_private(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament = auth_context.tournament
    try:
        await _set_tournament(tournament.id, datetime_utc.now() + timedelta(days=3), True)
        home = (await send_request(HTTPMethod.GET, "home"))["data"]
        assert home["current_tournament"] is None
        assert home["next_premiere"]["tournament_id"] == tournament.id
        assert home["next_premiere"]["signup_open"] is False

        await _set_tournament(tournament.id, datetime_utc.now() - timedelta(days=1), True)
        home = (await send_request(HTTPMethod.GET, "home"))["data"]
        assert home["current_tournament"]["tournament_id"] == tournament.id
        assert home["next_premiere"] is None

        await _set_tournament(tournament.id, datetime_utc.now() - timedelta(days=1), False)
        home = (await send_request(HTTPMethod.GET, "home"))["data"]
        assert home["current_tournament"] is None
        assert home["next_premiere"] is None
    finally:
        await _set_tournament(tournament.id, tournament.start_time, True)


@pytest.mark.asyncio(loop_scope="session")
async def test_overview_and_result(
    startup_and_shutdown_uvicorn_server: None, auth_context: AuthContext
) -> None:
    tournament_id = auth_context.tournament.id
    in_tournament = {"tournament_id": tournament_id}

    async with (
        inserted_stage(DUMMY_STAGE1.model_copy(update=in_tournament)) as stage,
        inserted_stage_item(
            DUMMY_STAGE_ITEM1.model_copy(
                update={"stage_id": stage.id, "ranking_id": auth_context.ranking.id}
            )
        ) as stage_item,
        inserted_round(DUMMY_ROUND1.model_copy(update={"stage_item_id": stage_item.id})) as round_,
        inserted_team(DUMMY_TEAM1.model_copy(update=in_tournament)) as team1,
        inserted_team(DUMMY_TEAM2.model_copy(update=in_tournament)) as team2,
        inserted_court(DUMMY_COURT1.model_copy(update=in_tournament)) as court,
        inserted_stage_item_input(
            StageItemInputInsertable(
                slot=0, team_id=team1.id, stage_item_id=stage_item.id, **in_tournament
            )
        ) as input1,
        inserted_stage_item_input(
            StageItemInputInsertable(
                slot=1, team_id=team2.id, stage_item_id=stage_item.id, **in_tournament
            )
        ) as input2,
    ):
        match = DUMMY_MATCH1.model_copy(
            update={
                "round_id": round_.id,
                "court_id": court.id,
                "stage_item_input1_id": input1.id,
                "stage_item_input2_id": input2.id,
            }
        )
        scorer = DUMMY_PLAYER1.model_copy(update=in_tournament)
        async with (
            inserted_match(match) as played,
            inserted_match(match) as pending,
            inserted_player(scorer) as player,
        ):
            await database.execute(
                query="UPDATE matches SET played = TRUE WHERE id = :id", values={"id": played.id}
            )
            await database.execute(
                query="UPDATE players SET goals = 4 WHERE id = :id", values={"id": player.id}
            )

            url = f"tournaments/{tournament_id}/overview"
            overview = (await send_request(HTTPMethod.GET, url))["data"]
            assert overview["next_match"]["match_id"] == pending.id
            assert [m["match_id"] for m in overview["latest_results"]] == [played.id]
            assert overview["latest_results"][0]["team1"]["name"] == team1.name
            assert overview["top_scorers"] == [
                {"player_id": player.id, "name": player.name, "goals": 4}
            ]
            assert overview["result"]["champion"] is None

            # Otras pruebas pueden haber dejado un podio para este mismo torneo.
            await database.execute(tournament_results.delete())
            await database.execute(
                query=tournament_results.insert().values(
                    tournament_id=tournament_id,
                    champion_team_id=team2.id,
                    runner_up_team_id=team1.id,
                )
            )
            try:
                url = f"tournaments/{tournament_id}/result"
                result = (await send_request(HTTPMethod.GET, url))["data"]
                assert result["champion"]["id"] == team2.id
                assert result["runner_up"]["id"] == team1.id
                assert result["top_scorer"]["player_id"] == player.id
            finally:
                await database.execute(
                    query=tournament_results.delete().where(
                        tournament_results.c.tournament_id == tournament_id
                    )
                )
