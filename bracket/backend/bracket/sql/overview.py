"""Consultas de la portada del sitio y la portada de cada torneo."""

from typing import Any

from bracket.database import database
from bracket.models.db.features import (
    MatchSummary,
    Premiere,
    TeamSummary,
    TopScorer,
    TournamentResult,
)
from bracket.utils.id_types import TournamentId

_HAS_PLAYED_MATCHES = """
    EXISTS (
        SELECT 1
        FROM matches AS m
        JOIN rounds AS r ON r.id = m.round_id
        JOIN stage_items AS si ON si.id = r.stage_item_id
        JOIN stages AS s ON s.id = si.stage_id
        WHERE s.tournament_id = t.id AND m.played
    )
"""


async def _get_public_tournaments(condition: str, order_by: str, limit: int) -> list[Premiere]:
    """Torneos públicos y abiertos que cumplen `condition` (SQL fijo, nunca del usuario)."""
    rows = await database.fetch_all(
        query=f"""
            SELECT
                t.id AS tournament_id,
                t.name,
                t.start_time,
                t.dashboard_endpoint,
                t.logo_path,
                t.announcement,
                t.signup_capacity,
                (
                    t.signup_enabled
                    AND t.start_time > NOW()
                    AND (t.signup_closes_at IS NULL OR t.signup_closes_at > NOW())
                ) AS signup_open,
                (
                    SELECT COUNT(*) FROM tournament_signups AS ts
                    WHERE ts.tournament_id = t.id AND ts.status = 'CONFIRMED'
                ) AS confirmed_count
            FROM tournaments AS t
            WHERE t.dashboard_public IS TRUE
            AND t.dashboard_endpoint <> ''
            AND t.status = 'OPEN'
            AND {condition}
            ORDER BY {order_by}
            LIMIT {int(limit)}
        """
    )
    return [Premiere.model_validate(dict(row._mapping)) for row in rows]


async def _get_featured_tournament(condition: str, order_by: str) -> Premiere | None:
    found = await _get_public_tournaments(condition, order_by, 1)
    return found[0] if found else None


async def sql_get_current_tournament() -> Premiere | None:
    """El torneo en juego: ya llegó su fecha o ya tiene partidos jugados."""
    return await _get_featured_tournament(
        f"(t.start_time <= NOW() OR {_HAS_PLAYED_MATCHES})", "t.start_time DESC, t.id DESC"
    )


_IS_UPCOMING = f"t.start_time > NOW() AND NOT {_HAS_PLAYED_MATCHES}"


async def sql_get_next_premiere() -> Premiere | None:
    return await _get_featured_tournament(_IS_UPCOMING, "t.start_time, t.id")


async def sql_get_premieres() -> list[Premiere]:
    return await _get_public_tournaments(_IS_UPCOMING, "t.start_time, t.id", 20)


async def _get_matches(
    tournament_id: TournamentId, condition: str, order_by: str, limit: int
) -> list[MatchSummary]:
    rows = await database.fetch_all(
        query=f"""
            SELECT
                m.id AS match_id,
                m.start_time,
                m.stage_item_input1_score AS score1,
                m.stage_item_input2_score AS score2,
                t1.id AS t1_id, t1.name AS t1_name, t1.emoji AS t1_emoji, t1.logo_path AS t1_logo,
                t2.id AS t2_id, t2.name AS t2_name, t2.emoji AS t2_emoji, t2.logo_path AS t2_logo
            FROM matches AS m
            JOIN rounds AS r ON r.id = m.round_id
            JOIN stage_items AS si ON si.id = r.stage_item_id
            JOIN stages AS s ON s.id = si.stage_id
            LEFT JOIN stage_item_inputs AS i1 ON i1.id = m.stage_item_input1_id
            LEFT JOIN stage_item_inputs AS i2 ON i2.id = m.stage_item_input2_id
            LEFT JOIN teams AS t1 ON t1.id = i1.team_id
            LEFT JOIN teams AS t2 ON t2.id = i2.team_id
            WHERE s.tournament_id = :tournament_id
            AND r.is_draft IS FALSE
            AND {condition}
            ORDER BY {order_by}
            LIMIT {int(limit)}
        """,
        values={"tournament_id": tournament_id},
    )

    def team(row: dict[str, Any], prefix: str) -> TeamSummary | None:
        if row[f"{prefix}_id"] is None:
            return None
        return TeamSummary(
            id=row[f"{prefix}_id"],
            name=row[f"{prefix}_name"],
            emoji=row[f"{prefix}_emoji"],
            logo_path=row[f"{prefix}_logo"],
        )

    return [
        MatchSummary(
            match_id=row["match_id"],
            start_time=row["start_time"],
            score1=row["score1"],
            score2=row["score2"],
            team1=team(row, "t1"),
            team2=team(row, "t2"),
        )
        for row in (dict(record._mapping) for record in rows)
    ]


async def sql_get_next_match(tournament_id: TournamentId) -> MatchSummary | None:
    """Próximo partido sin jugar; primero los que ya tienen los dos equipos definidos."""
    matches = await _get_matches(
        tournament_id,
        "NOT m.played",
        "(t1.id IS NULL OR t2.id IS NULL), m.start_time NULLS LAST, m.id",
        1,
    )
    return matches[0] if matches else None


async def sql_get_latest_results(tournament_id: TournamentId) -> list[MatchSummary]:
    return await _get_matches(
        tournament_id, "m.played", "m.start_time DESC NULLS LAST, m.id DESC", 5
    )


async def sql_get_top_scorers(tournament_id: TournamentId, limit: int = 5) -> list[TopScorer]:
    rows = await database.fetch_all(
        query=f"""
            SELECT id AS player_id, name, goals
            FROM players
            WHERE tournament_id = :tournament_id AND goals > 0
            ORDER BY goals DESC, assists DESC, name, id
            LIMIT {int(limit)}
        """,
        values={"tournament_id": tournament_id},
    )
    return [TopScorer.model_validate(dict(row._mapping)) for row in rows]


async def sql_get_tournament_result(tournament_id: TournamentId) -> TournamentResult:
    """Podio guardado en `tournament_results`. Vacío mientras no haya campeón."""
    rows = await database.fetch_all(
        query="""
            SELECT
                (t.id = tr.champion_team_id) AS is_champion,
                t.id, t.name, t.emoji, t.logo_path
            FROM tournament_results AS tr
            JOIN teams AS t ON t.id IN (tr.champion_team_id, tr.runner_up_team_id)
            WHERE tr.tournament_id = :tournament_id
        """,
        values={"tournament_id": tournament_id},
    )
    teams = {
        bool(row._mapping["is_champion"]): TeamSummary.model_validate(dict(row._mapping))
        for row in rows
    }
    if True not in teams:
        return TournamentResult()

    scorers = await sql_get_top_scorers(tournament_id, limit=1)
    return TournamentResult(
        champion=teams[True],
        runner_up=teams.get(False),
        top_scorer=scorers[0] if scorers else None,
    )
