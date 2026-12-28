"""Partidos que se están jugando ahora."""

from bracket.database import database
from bracket.models.db.features import LiveMatch, LiveStateBody, TeamSummary
from bracket.utils.id_types import MatchId, TournamentId

# El bot informa al menos cada 5 segundos: pasado este margen se lo da por caído.
STALE_SECONDS = 20


async def sql_match_is_playable(tournament_id: TournamentId, match_id: MatchId) -> bool:
    found = await database.fetch_val(
        query="""
            SELECT m.id FROM matches AS m
            JOIN rounds AS r ON r.id = m.round_id
            JOIN stage_items AS si ON si.id = r.stage_item_id
            JOIN stages AS s ON s.id = si.stage_id
            WHERE m.id = :match_id AND s.tournament_id = :tournament_id AND m.played IS FALSE
        """,
        values={"match_id": match_id, "tournament_id": tournament_id},
    )
    return found is not None


async def sql_save_live_state(match_id: MatchId, state: LiveStateBody) -> None:
    await database.execute(
        query="""
            INSERT INTO match_live
                (match_id, score1, score2, phase, clock_seconds, half_seconds, running)
            VALUES
                (:match_id, :score1, :score2, :phase, :clock_seconds, :half_seconds, :running)
            ON CONFLICT (match_id) DO UPDATE SET
                score1 = EXCLUDED.score1,
                score2 = EXCLUDED.score2,
                phase = EXCLUDED.phase,
                clock_seconds = EXCLUDED.clock_seconds,
                half_seconds = EXCLUDED.half_seconds,
                running = EXCLUDED.running,
                updated_at = NOW()
        """,
        values={"match_id": match_id, **state.model_dump()},
    )


async def sql_delete_live_state(tournament_id: TournamentId, match_id: MatchId) -> None:
    await database.execute(
        query="""
            DELETE FROM match_live WHERE match_id = :match_id AND match_id IN (
                SELECT m.id FROM matches AS m
                JOIN rounds AS r ON r.id = m.round_id
                JOIN stage_items AS si ON si.id = r.stage_item_id
                JOIN stages AS s ON s.id = si.stage_id
                WHERE s.tournament_id = :tournament_id
            )
        """,
        values={"match_id": match_id, "tournament_id": tournament_id},
    )


async def sql_get_live_matches() -> list[LiveMatch]:
    """Solo torneos públicos. El reloj se adelanta lo que pasó desde el último informe."""
    rows = await database.fetch_all(
        query=f"""
            SELECT
                m.id AS match_id,
                t.id AS tournament_id,
                t.name AS tournament_name,
                t.dashboard_endpoint,
                si.name AS stage_name,
                l.score1, l.score2, l.phase, l.half_seconds, l.running,
                l.clock_seconds + CASE WHEN l.running
                    THEN FLOOR(EXTRACT(EPOCH FROM NOW() - l.updated_at))::int ELSE 0
                END AS clock_seconds,
                t1.id AS t1_id, t1.name AS t1_name, t1.emoji AS t1_emoji, t1.logo_path AS t1_logo,
                t2.id AS t2_id, t2.name AS t2_name, t2.emoji AS t2_emoji, t2.logo_path AS t2_logo
            FROM match_live AS l
            JOIN matches AS m ON m.id = l.match_id
            JOIN rounds AS r ON r.id = m.round_id
            JOIN stage_items AS si ON si.id = r.stage_item_id
            JOIN stages AS s ON s.id = si.stage_id
            JOIN tournaments AS t ON t.id = s.tournament_id
            JOIN stage_item_inputs AS i1 ON i1.id = m.stage_item_input1_id
            JOIN stage_item_inputs AS i2 ON i2.id = m.stage_item_input2_id
            JOIN teams AS t1 ON t1.id = i1.team_id
            JOIN teams AS t2 ON t2.id = i2.team_id
            WHERE m.played IS FALSE
            AND t.dashboard_public IS TRUE
            AND t.dashboard_endpoint <> ''
            AND t.status = 'OPEN'
            AND l.updated_at > NOW() - INTERVAL '{STALE_SECONDS} seconds'
            ORDER BY l.updated_at DESC, m.id
        """
    )

    def team(row: dict, prefix: str) -> TeamSummary:
        return TeamSummary(
            id=row[f"{prefix}_id"],
            name=row[f"{prefix}_name"],
            emoji=row[f"{prefix}_emoji"],
            logo_path=row[f"{prefix}_logo"],
        )

    return [
        LiveMatch.model_validate({**row, "team1": team(row, "t1"), "team2": team(row, "t2")})
        for row in (dict(record._mapping) for record in rows)
    ]
