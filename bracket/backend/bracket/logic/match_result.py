"""Cargar, corregir y anular el resultado de un partido, con todo lo que depende de él."""

from fastapi import HTTPException
from starlette import status

from bracket.database import database
from bracket.logic.ranking.calculation import recalculate_ranking_for_stage_item
from bracket.logic.ranking.elimination import update_inputs_in_subsequent_elimination_rounds
from bracket.models.db.match import Match, MatchFinishBody
from bracket.models.db.stage_item import StageType
from bracket.models.db.util import StageItemWithRounds
from bracket.sql.fan import sql_clear_match_fan_state, sql_mark_match_finished
from bracket.sql.matches import (
    sql_count_players_in_tournament,
    sql_finish_match,
    sql_get_match_for_update,
    sql_reset_match,
)
from bracket.sql.rounds import get_round_by_id
from bracket.sql.stage_item_inputs import get_stage_item_input_by_id
from bracket.sql.stage_items import get_stage_item
from bracket.utils.id_types import MatchId, RoundId, TournamentId
from bracket.utils.types import assert_some


def _bad_request(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, detail)


async def validate_player_stats(tournament_id: TournamentId, body: MatchFinishBody) -> None:
    player_ids = [stat.player_id for stat in body.player_stats]
    if len(player_ids) != len(set(player_ids)):
        raise _bad_request("A player cannot appear more than once in player_stats")
    if await sql_count_players_in_tournament(player_ids, tournament_id) != len(player_ids):
        raise _bad_request("One or more players in player_stats do not belong to this tournament")


async def _lock(match_id: MatchId) -> Match:
    match = await sql_get_match_for_update(match_id)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match not found")
    return match


async def _stage_item_of(
    tournament_id: TournamentId, round_id: RoundId
) -> StageItemWithRounds:
    round_ = await get_round_by_id(tournament_id, round_id)
    return await get_stage_item(tournament_id, round_.stage_item_id)


def _dependents_were_played(stage_item: StageItemWithRounds, match_id: MatchId) -> bool:
    return any(
        match.played
        and match_id
        in (
            match.stage_item_input1_winner_from_match_id,
            match.stage_item_input2_winner_from_match_id,
        )
        for round_ in stage_item.rounds
        for match in round_.matches
    )


async def _refresh(tournament_id: TournamentId, match: Match) -> None:
    """Tablas, campeón y llave a partir de los resultados actuales."""
    stage_item = await _stage_item_of(tournament_id, match.round_id)
    await recalculate_ranking_for_stage_item(tournament_id, stage_item)

    if stage_item.type == StageType.SINGLE_ELIMINATION:
        # Se relee: el avance en la llave depende del resultado recién guardado.
        stage_item = await _stage_item_of(tournament_id, match.round_id)
        await update_inputs_in_subsequent_elimination_rounds(
            match.round_id, stage_item, {match.id}
        )


async def _team_ids(tournament_id: TournamentId, match: Match) -> tuple[int, int]:
    teams = []
    for input_id in (match.stage_item_input1_id, match.stage_item_input2_id):
        item = (
            None
            if input_id is None
            else await get_stage_item_input_by_id(tournament_id, input_id)
        )
        if item is None or getattr(item, "team_id", None) is None:
            raise _bad_request("Match does not have two assigned teams")
        teams.append(assert_some(getattr(item, "team_id")))
    return teams[0], teams[1]


async def save_match_result(
    tournament_id: TournamentId,
    match_id: MatchId,
    body: MatchFinishBody,
    *,
    allow_correction: bool,
) -> None:
    """Carga el resultado. Con `allow_correction`, también reemplaza uno ya cargado."""
    await validate_player_stats(tournament_id, body)

    async with database.transaction():
        match = await _lock(match_id)
        if match.played and not allow_correction:
            raise _bad_request("Match has already been played")

        team1_id, team2_id = await _team_ids(tournament_id, match)
        for stat in body.player_stats:
            if stat.team_id not in (team1_id, team2_id):
                raise _bad_request(f"Player {stat.player_id} has an invalid team")

        score1, score2 = body.stage_item_input1_score, body.stage_item_input2_score
        if allow_correction:
            for team_id, score in ((team1_id, score1), (team2_id, score2)):
                if sum(s.goals for s in body.player_stats if s.team_id == team_id) > score:
                    raise _bad_request("Hay más goles de jugadores que goles en el marcador")

            stage_item = await _stage_item_of(tournament_id, match.round_id)
            if stage_item.type == StageType.SINGLE_ELIMINATION:
                if score1 == score2:
                    raise _bad_request(
                        "En una llave tiene que haber ganador: cargá el marcador con el desempate"
                    )
                winner_changes = match.played and (score1 > score2) != (
                    match.stage_item_input1_score > match.stage_item_input2_score
                )
                if winner_changes and _dependents_were_played(stage_item, match_id):
                    raise _bad_request("Primero anulá el partido de la ronda siguiente")

        was_played = match.played
        if was_played:
            await sql_reset_match(match_id)

        await sql_finish_match(
            match_id=match_id,
            team_1_id=team1_id,
            team_2_id=team2_id,
            team_1_score=score1,
            team_2_score=score2,
            player_stats=body.player_stats,
        )
        # Una corrección no reabre la votación de la figura.
        if not was_played:
            await sql_mark_match_finished(match_id)

        await _refresh(tournament_id, match)


async def reset_match_result(tournament_id: TournamentId, match_id: MatchId) -> None:
    """Deja el partido como no jugado."""
    async with database.transaction():
        match = await _lock(match_id)
        if not match.played:
            raise _bad_request("Match has not been played")

        stage_item = await _stage_item_of(tournament_id, match.round_id)
        if stage_item.type == StageType.SINGLE_ELIMINATION and _dependents_were_played(
            stage_item, match_id
        ):
            raise _bad_request("Primero anulá el partido de la ronda siguiente")

        await sql_reset_match(match_id)
        await sql_clear_match_fan_state(match_id)
        await _refresh(tournament_id, match)
