from collections import defaultdict

from fastapi import HTTPException
from pydantic import BaseModel
from starlette import status

from bracket.logic.ranking.calculation import (
    determine_team_ranking_for_stage_item,
    recalculate_ranking_for_stage_item,
)
from bracket.logic.ranking.statistics import TeamStatistics
from bracket.logic.scheduling.groups_cup import best_third_groups, cup_slots_with_thirds
from bracket.models.db.stage_item_inputs import (
    StageItemInputEmpty,
    StageItemInputFinal,
    StageItemInputTentative,
)
from bracket.models.db.team import Team
from bracket.models.db.util import StageItemWithRounds, StageWithStageItems
from bracket.sql.groups_cup import (
    GroupCupSettings,
    sql_get_group_cup_settings,
    sql_set_cup_input,
)
from bracket.sql.matches import (
    clear_scores_for_matches_in_stage_item,
    sql_reset_match,
    sql_set_input_ids_for_match,
)
from bracket.sql.rankings import get_ranking_for_stage_item
from bracket.sql.stage_item_inputs import (
    get_stage_item_input_by_id,
    sql_set_team_id_for_stage_item_input,
)
from bracket.sql.stage_items import get_stage_item
from bracket.sql.stages import get_full_tournament_details
from bracket.utils.id_types import (
    StageId,
    StageItemId,
    StageItemInputId,
    TournamentId,
)
from bracket.utils.types import assert_some

StageItemXTeamRanking = dict[StageItemId, list[tuple[StageItemInputId, TeamStatistics]]]


class StageItemInputUpdate(BaseModel):
    stage_item_input: StageItemInputTentative
    team: Team


def determine_team_id(
    winner_from_stage_item_id: StageItemId,
    winner_position: int,
    stage_item_x_team_rankings: StageItemXTeamRanking,
) -> StageItemInputId:
    """
    Determine the team ID for a stage item input that didn't have a team assigned yet.

    Returns a team that was chosen from a previous stage item ranking.
    """

    team_ranking = stage_item_x_team_rankings[winner_from_stage_item_id]
    msg = (
        "Winner position is out of range of ranking of previous stage item. "
        f"Ranking has size: {len(team_ranking)}, winner position: {winner_position}"
    )
    assert len(team_ranking) >= winner_position, msg
    return team_ranking[winner_position - 1][0]


async def get_team_update_for_input(
    tournament_id: TournamentId,
    stage_item_input: StageItemInputTentative,
    stage_item_x_team_rankings: StageItemXTeamRanking,
) -> StageItemInputUpdate:
    target_stage_item_input_id = determine_team_id(
        stage_item_input.winner_from_stage_item_id,
        stage_item_input.winner_position,
        stage_item_x_team_rankings,
    )
    target_stage_item_input = await get_stage_item_input_by_id(
        tournament_id, target_stage_item_input_id
    )
    if isinstance(target_stage_item_input, StageItemInputEmpty):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please first assign teams to all stage items in the current stage.",
        )

    assert isinstance(target_stage_item_input, StageItemInputFinal), (
        f"Unexpected stage item type: {type(target_stage_item_input)}"
    )
    return StageItemInputUpdate(
        stage_item_input=stage_item_input, team=target_stage_item_input.team
    )


async def get_team_rankings_lookup_for_tournament(
    tournament_id: TournamentId, stages: list[StageWithStageItems]
) -> StageItemXTeamRanking:
    stage_items = {
        stage_item.id: stage_item for stage in stages for stage_item in stage.stage_items
    }
    return {
        stage_item_id: determine_team_ranking_for_stage_item(
            stage_item,
            assert_some(await get_ranking_for_stage_item(tournament_id, stage_item.id)),
        )
        for stage_item_id, stage_item in stage_items.items()
    }


async def get_updates_to_inputs_in_activated_stage(
    tournament_id: TournamentId, stage_id: StageId
) -> dict[StageItemId, list[StageItemInputUpdate]]:
    """
    Gets the team_id updates for stage item inputs of the newly activated stage.
    """
    stages = await get_full_tournament_details(tournament_id)
    team_rankings_per_stage_item = await get_team_rankings_lookup_for_tournament(
        tournament_id, stages
    )
    activated_stage = next((stage for stage in stages if stage.id == stage_id), None)
    assert activated_stage

    settings = await sql_get_group_cup_settings(tournament_id)
    if settings is not None and settings.cup_stage_id == stage_id:
        return get_cup_updates(stages, settings, team_rankings_per_stage_item)

    result = defaultdict(list)

    for stage_item in activated_stage.stage_items:
        for stage_item_input in stage_item.inputs:
            if isinstance(stage_item_input, StageItemInputTentative):
                result[stage_item.id].append(
                    await get_team_update_for_input(
                        tournament_id, stage_item_input, team_rankings_per_stage_item
                    )
                )

    return dict(result)


def get_group_and_cup_items(
    stages: list[StageWithStageItems], settings: GroupCupSettings
) -> tuple[list[StageItemWithRounds], StageItemWithRounds]:
    by_id = {stage.id: stage for stage in stages}
    groups = sorted(by_id[settings.group_stage_id].stage_items, key=lambda item: item.id)
    cups = by_id[settings.cup_stage_id].stage_items
    expected = len(groups) * settings.qualifiers_per_group + settings.best_thirds
    if len(cups) != 1 or cups[0].team_count != expected:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Los grupos o la copa se modificaron a mano; no se puede armar la copa",
        )
    return groups, cups[0]


def count_pending_matches(groups: list[StageItemWithRounds]) -> int:
    return sum(
        not match.played for group in groups for round_ in group.rounds for match in round_.matches
    )


def get_cup_updates(
    stages: list[StageWithStageItems],
    settings: GroupCupSettings,
    rankings: StageItemXTeamRanking,
) -> dict[StageItemId, list[StageItemInputUpdate]]:
    groups, cup = get_group_and_cup_items(stages, settings)
    if (pending := count_pending_matches(groups)) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Faltan cargar {pending} partidos de grupos",
        )

    teams = {
        input_.id: input_.team
        for group in groups
        for input_ in group.inputs
        if isinstance(input_, StageItemInputFinal)
    }
    if any(len(teams.keys() & {i.id for i in g.inputs}) != len(g.inputs) for g in groups):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hay lugares de grupo sin equipo",
        )

    position = settings.qualifiers_per_group + 1
    thirds: list[int] = []
    if settings.best_thirds > 0:
        rows = [group.standings for group in groups]
        thirds = best_third_groups([r[position - 1] for r in rows], settings.best_thirds)

    slots = cup_slots_with_thirds(len(groups), settings.qualifiers_per_group, thirds)
    updates = []
    for input_, slot in zip(cup.inputs, slots, strict=True):
        group = groups[assert_some(slot.group)]
        updates.append(
            StageItemInputUpdate(
                stage_item_input=StageItemInputTentative(
                    id=input_.id,
                    slot=input_.slot,
                    tournament_id=input_.tournament_id,
                    stage_item_id=cup.id,
                    winner_from_stage_item_id=group.id,
                    winner_position=slot.position,
                ),
                team=teams[determine_team_id(group.id, slot.position, rankings)],
            )
        )
    return {cup.id: updates}


async def update_matches_in_activated_stage(tournament_id: TournamentId, stage_id: StageId) -> None:
    """
    Sets the team_id for stage item inputs of the newly activated stage.
    """
    updates_per_stage_item = await get_updates_to_inputs_in_activated_stage(tournament_id, stage_id)
    settings = await sql_get_group_cup_settings(tournament_id)
    is_cup = settings is not None and settings.cup_stage_id == stage_id

    for stage_item_updates in updates_per_stage_item.values():
        if is_cup:
            # Los mejores terceros pueden cambiar de lugar: se vacía antes para no chocar
            # con las restricciones de unicidad.
            for update in stage_item_updates:
                await sql_set_cup_input(update.stage_item_input.id, None, None, None)

        for update in stage_item_updates:
            input_ = update.stage_item_input
            await sql_set_cup_input(
                input_.id,
                input_.winner_from_stage_item_id,
                input_.winner_position,
                update.team.id,
            )


async def update_matches_in_deactivated_stage(
    tournament_id: TournamentId, deactivated_stage: StageWithStageItems
) -> None:
    """
    Unsets the team_id for stage item inputs of the newly deactivated stage.
    """
    settings = await sql_get_group_cup_settings(tournament_id)

    for stage_item in deactivated_stage.stage_items:
        # Deshacer cada resultado, incluidas las estadísticas de jugadores.
        for round_ in stage_item.rounds:
            for match in round_.matches:
                if match.played:
                    await sql_reset_match(match.id)
        await clear_scores_for_matches_in_stage_item(tournament_id, stage_item.id)

        for stage_item_input in stage_item.inputs:
            if stage_item_input.winner_from_stage_item_id is not None:
                await sql_set_team_id_for_stage_item_input(tournament_id, stage_item_input.id, None)

            # Los lugares de mejores terceros vuelven a quedar sin definir.
            if (
                settings is not None
                and settings.cup_stage_id == deactivated_stage.id
                and (stage_item_input.winner_position or 0) > settings.qualifiers_per_group
            ):
                await sql_set_cup_input(stage_item_input.id, None, None, None)

        refreshed = await get_stage_item(tournament_id, stage_item.id)
        await recalculate_ranking_for_stage_item(tournament_id, refreshed)
        # Las rondas siguientes se quedan sin los ganadores que se acaban de anular.
        for round_ in refreshed.rounds:
            for match in round_.matches:
                sources = (
                    match.stage_item_input1_winner_from_match_id,
                    match.stage_item_input2_winner_from_match_id,
                )
                if sources != (None, None):
                    current = (match.stage_item_input1_id, match.stage_item_input2_id)
                    await sql_set_input_ids_for_match(
                        match.round_id,
                        match.id,
                        [None if s is not None else i for s, i in zip(sources, current)],
                    )
