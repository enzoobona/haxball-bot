"""
Detecta al campeón y lo guarda en `tournament_results` (lo leen la web, el stream y la tabla
de títulos).

- Con copa (eliminación simple): gana quien gana la final. Si hay varias llaves en la última
  fase, vale la primera que se creó (las otras son copas secundarias).
- Sin copa, con una sola tabla en la última fase: el primero, cuando se jugaron todos los
  partidos. En sistema suizo además hay que archivar el torneo, porque pueden sumarse rondas.
"""

from bracket.database import database
from bracket.models.db.stage_item import StageType
from bracket.models.db.stage_item_inputs import StageItemInputFinal
from bracket.models.db.tournament import TournamentStatus
from bracket.models.db.util import StageItemWithRounds, StageWithStageItems
from bracket.sql.stages import get_full_tournament_details
from bracket.sql.tournaments import sql_get_tournament
from bracket.utils.id_types import TeamId, TournamentId
from bracket.utils.logging import logger

Podium = tuple[TeamId, TeamId]


def _cup_podium(cup: StageItemWithRounds) -> Podium | None:
    rounds = sorted(cup.rounds, key=lambda r: r.id)
    if not rounds or len(rounds[-1].matches) != 1:
        return None

    final = rounds[-1].matches[0]
    first, second = final.stage_item_input1, final.stage_item_input2
    score1, score2 = final.stage_item_input1_score, final.stage_item_input2_score
    if (
        not final.played
        or score1 == score2
        or not isinstance(first, StageItemInputFinal)
        or not isinstance(second, StageItemInputFinal)
    ):
        return None

    winner, loser = (first, second) if score1 > score2 else (second, first)
    return winner.team_id, loser.team_id


def _table_podium(table: StageItemWithRounds, *, archived: bool) -> Podium | None:
    matches = [match for round_ in table.rounds for match in round_.matches]
    if not matches or not all(match.played for match in matches):
        return None
    if table.type == StageType.SWISS and not archived:
        return None

    teams = {
        input_.id: input_.team_id
        for input_ in table.inputs
        if isinstance(input_, StageItemInputFinal)
    }
    ordered = sorted(table.standings, key=lambda row: row.position)
    podium = [teams[r.stage_item_input_id] for r in ordered if r.stage_item_input_id in teams]
    return (podium[0], podium[1]) if len(podium) > 1 else None


def find_podium(stages: list[StageWithStageItems], *, archived: bool) -> Podium | None:
    with_items = [stage for stage in stages if stage.stage_items]
    if not with_items:
        return None

    items = sorted(max(with_items, key=lambda s: s.id).stage_items, key=lambda i: i.id)
    cups = [item for item in items if item.type == StageType.SINGLE_ELIMINATION]
    if cups:
        return _cup_podium(cups[0])

    return _table_podium(items[0], archived=archived) if len(items) == 1 else None


async def sync_tournament_result(tournament_id: TournamentId) -> None:
    """Deja `tournament_results` de acuerdo con los partidos cargados."""
    tournament = await sql_get_tournament(tournament_id)
    podium = find_podium(
        await get_full_tournament_details(tournament_id),
        archived=tournament.status is TournamentStatus.ARCHIVED,
    )

    if podium is None:
        await database.execute(
            "DELETE FROM tournament_results WHERE tournament_id = :tournament_id",
            values={"tournament_id": tournament_id},
        )
        return

    await database.execute(
        """
        INSERT INTO tournament_results (tournament_id, champion_team_id, runner_up_team_id)
        VALUES (:tournament_id, :champion, :runner_up)
        ON CONFLICT (tournament_id) DO UPDATE
        SET champion_team_id = EXCLUDED.champion_team_id,
            runner_up_team_id = EXCLUDED.runner_up_team_id,
            decided_at = now()
        WHERE (tournament_results.champion_team_id, tournament_results.runner_up_team_id)
            IS DISTINCT FROM (EXCLUDED.champion_team_id, EXCLUDED.runner_up_team_id)
        """,
        values={"tournament_id": tournament_id, "champion": podium[0], "runner_up": podium[1]},
    )


async def backfill_tournament_results() -> None:
    """Al arrancar: registra los torneos que terminaron antes de que existiera la detección.

    Nunca debe impedir que arranque la aplicación.
    """
    rows = await database.fetch_all(
        "SELECT id FROM tournaments WHERE id NOT IN (SELECT tournament_id FROM tournament_results)"
    )
    for row in rows:
        try:
            await sync_tournament_result(TournamentId(row["id"]))
        except Exception as exc:
            logger.error(f"Could not compute the result of tournament {row['id']}: {exc!r}")
