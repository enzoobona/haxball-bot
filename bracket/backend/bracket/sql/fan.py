"""Consultas del prode y de la figura del partido."""

from hashlib import sha256
from typing import Any

from bracket.database import database
from bracket.logic.prode import prediction_points
from bracket.models.db.features import (
    MvpCandidate,
    MvpMatch,
    ProdeMatch,
    ProdeRow,
    TeamSummary,
)
from bracket.utils.id_types import MatchId, TournamentId, UserId

MVP_VOTING_MINUTES = 30

# Partidos visibles (sin rondas en borrador) con sus dos equipos definidos.
_MATCHES = """
    FROM matches AS m
    JOIN rounds AS r ON r.id = m.round_id
    JOIN stage_items AS si ON si.id = r.stage_item_id
    JOIN stages AS s ON s.id = si.stage_id
    JOIN stage_item_inputs AS i1 ON i1.id = m.stage_item_input1_id
    JOIN stage_item_inputs AS i2 ON i2.id = m.stage_item_input2_id
    JOIN teams AS t1 ON t1.id = i1.team_id
    JOIN teams AS t2 ON t2.id = i2.team_id
    LEFT JOIN match_fan_state AS f ON f.match_id = m.id
"""

_MATCH_COLUMNS = """
    m.id AS match_id,
    m.start_time,
    m.played,
    m.stage_item_input1_score AS score1,
    m.stage_item_input2_score AS score2,
    t1.id AS t1_id, t1.name AS t1_name, t1.emoji AS t1_emoji, t1.logo_path AS t1_logo,
    t2.id AS t2_id, t2.name AS t2_name, t2.emoji AS t2_emoji, t2.logo_path AS t2_logo
"""

# El prode se cierra cuando arranca el partido (lo avisa el bot) o a su hora programada.
_IS_OPEN = """
    (
        NOT m.played
        AND f.predictions_closed_at IS NULL
        AND (m.start_time IS NULL OR m.start_time > NOW())
    )
"""


def _team(row: dict[str, Any], prefix: str) -> TeamSummary:
    return TeamSummary(
        id=row[f"{prefix}_id"],
        name=row[f"{prefix}_name"],
        emoji=row[f"{prefix}_emoji"],
        logo_path=row[f"{prefix}_logo"],
    )


async def sql_is_prediction_open(tournament_id: TournamentId, match_id: MatchId) -> bool | None:
    """None si el partido no existe en el torneo o todavía no tiene los dos equipos."""
    return await database.fetch_val(
        query=f"""
            SELECT {_IS_OPEN} {_MATCHES}
            WHERE s.tournament_id = :tournament_id AND m.id = :match_id AND r.is_draft IS FALSE
        """,
        values={"tournament_id": tournament_id, "match_id": match_id},
    )


async def sql_save_prediction(match_id: MatchId, user_id: UserId, score1: int, score2: int) -> None:
    await database.execute(
        query="""
            INSERT INTO prode_predictions (match_id, user_id, score1, score2)
            VALUES (:match_id, :user_id, :score1, :score2)
            ON CONFLICT (match_id, user_id)
            DO UPDATE SET score1 = EXCLUDED.score1, score2 = EXCLUDED.score2
        """,
        values={"match_id": match_id, "user_id": user_id, "score1": score1, "score2": score2},
    )


async def sql_close_predictions(match_id: MatchId) -> None:
    await database.execute(
        query="""
            INSERT INTO match_fan_state (match_id, predictions_closed_at)
            VALUES (:match_id, NOW())
            ON CONFLICT (match_id) DO UPDATE SET predictions_closed_at = NOW()
        """,
        values={"match_id": match_id},
    )


async def sql_mark_match_finished(match_id: MatchId) -> None:
    await database.execute(
        query="""
            INSERT INTO match_fan_state (match_id, finished_at)
            VALUES (:match_id, NOW())
            ON CONFLICT (match_id) DO UPDATE SET finished_at = NOW()
        """,
        values={"match_id": match_id},
    )


async def sql_clear_match_fan_state(match_id: MatchId) -> None:
    """El partido se va a jugar de nuevo: se reabre el prode y se anulan los votos."""
    for table in ("match_fan_state", "mvp_votes"):
        await database.execute(
            query=f"DELETE FROM {table} WHERE match_id = :match_id",
            values={"match_id": match_id},
        )


async def sql_get_prode_matches(
    tournament_id: TournamentId, user_id: UserId | None
) -> list[ProdeMatch]:
    """Primero los abiertos (en orden de juego) y después los últimos 10 cerrados."""
    rows = await database.fetch_all(
        query=f"""
            SELECT {_MATCH_COLUMNS}, {_IS_OPEN} AS open,
                p.score1 AS my_score1, p.score2 AS my_score2
            {_MATCHES}
            LEFT JOIN prode_predictions AS p
                ON p.match_id = m.id AND p.user_id = CAST(:user_id AS BIGINT)
            WHERE s.tournament_id = :tournament_id AND r.is_draft IS FALSE
            ORDER BY m.start_time NULLS LAST, m.id
        """,
        values={"tournament_id": tournament_id, "user_id": user_id},
    )
    matches = []
    for row in (dict(record._mapping) for record in rows):
        mine = row["my_score1"] is not None
        matches.append(
            ProdeMatch(
                match_id=row["match_id"],
                start_time=row["start_time"],
                team1=_team(row, "t1"),
                team2=_team(row, "t2"),
                score1=row["score1"],
                score2=row["score2"],
                played=row["played"],
                open=row["open"],
                my_score1=row["my_score1"],
                my_score2=row["my_score2"],
                my_points=prediction_points(
                    row["my_score1"], row["my_score2"], row["score1"], row["score2"]
                )
                if mine and row["played"]
                else None,
            )
        )
    closed = [match for match in matches if not match.open]
    return [match for match in matches if match.open] + list(reversed(closed))[:10]


async def sql_get_prode_ranking(
    tournament_id: TournamentId, user_id: UserId | None
) -> list[ProdeRow]:
    rows = await database.fetch_all(
        query=f"""
            SELECT
                p.user_id,
                COALESCE(pp.name, u.name) AS name,
                p.score1 AS predicted1,
                p.score2 AS predicted2,
                m.played,
                m.stage_item_input1_score AS score1,
                m.stage_item_input2_score AS score2
            {_MATCHES}
            JOIN prode_predictions AS p ON p.match_id = m.id
            JOIN users AS u ON u.id = p.user_id
            LEFT JOIN player_profiles AS pp ON pp.user_id = u.id
            WHERE s.tournament_id = :tournament_id AND r.is_draft IS FALSE
        """,
        values={"tournament_id": tournament_id},
    )
    table: dict[int, ProdeRow] = {}
    for row in (dict(record._mapping) for record in rows):
        entry = table.setdefault(
            row["user_id"],
            ProdeRow(
                name=row["name"],
                points=0,
                exact=0,
                hits=0,
                predictions=0,
                is_me=row["user_id"] == user_id,
            ),
        )
        entry.predictions += 1
        if row["played"]:
            points = prediction_points(
                row["predicted1"], row["predicted2"], row["score1"], row["score2"]
            )
            entry.points += points
            entry.hits += int(points > 0)
            entry.exact += int(
                (row["predicted1"], row["predicted2"]) == (row["score1"], row["score2"])
            )
    return sorted(table.values(), key=lambda r: (-r.points, -r.exact, r.name.lower()))


async def sql_get_mvp_matches(tournament_id: TournamentId, voter_key: str | None) -> list[MvpMatch]:
    """Los últimos 5 partidos terminados, con candidatos y votos. Primero el más reciente."""
    rows = await database.fetch_all(
        query=f"""
            SELECT {_MATCH_COLUMNS},
                f.finished_at + make_interval(mins => {MVP_VOTING_MINUTES}) AS closes_at,
                f.finished_at + make_interval(mins => {MVP_VOTING_MINUTES}) > NOW() AS open
            {_MATCHES}
            WHERE s.tournament_id = :tournament_id AND r.is_draft IS FALSE
            AND m.played AND f.finished_at IS NOT NULL
            ORDER BY f.finished_at DESC, m.id DESC
            LIMIT 5
        """,
        values={"tournament_id": tournament_id},
    )
    matches = []
    for row in (dict(record._mapping) for record in rows):
        candidates = await _get_mvp_candidates(row["match_id"], row["t1_id"], row["t2_id"])
        my_vote = None
        if voter_key is not None:
            my_vote = await database.fetch_val(
                query="""
                    SELECT player_id FROM mvp_votes
                    WHERE match_id = :match_id AND voter_key = :voter_key
                """,
                values={"match_id": row["match_id"], "voter_key": voter_key},
            )
        matches.append(
            MvpMatch(
                match_id=row["match_id"],
                team1=_team(row, "t1"),
                team2=_team(row, "t2"),
                score1=row["score1"],
                score2=row["score2"],
                open=row["open"],
                closes_at=row["closes_at"],
                candidates=candidates,
                total_votes=sum(candidate.votes for candidate in candidates),
                my_player_id=my_vote,
            )
        )
    return matches


async def _get_mvp_candidates(match_id: int, team1_id: int, team2_id: int) -> list[MvpCandidate]:
    """Los planteles de los dos equipos, más los suplentes que figuren en las estadísticas."""
    rows = await database.fetch_all(
        query="""
            WITH candidates AS (
                SELECT player_id, team_id FROM players_x_teams
                WHERE team_id IN (:team1_id, :team2_id)
                UNION
                SELECT player_id, team_id FROM match_player_stats WHERE match_id = :match_id
            )
            SELECT DISTINCT ON (p.id)
                p.id AS player_id,
                p.name,
                t.id AS team_id,
                t.name AS team_name,
                (
                    SELECT COUNT(*) FROM mvp_votes AS v
                    WHERE v.match_id = :match_id AND v.player_id = p.id
                ) AS votes
            FROM candidates AS c
            JOIN players AS p ON p.id = c.player_id
            LEFT JOIN teams AS t ON t.id = c.team_id
            ORDER BY p.id
        """,
        values={"match_id": match_id, "team1_id": team1_id, "team2_id": team2_id},
    )
    found = [MvpCandidate.model_validate(dict(row._mapping)) for row in rows]
    return sorted(found, key=lambda c: (-c.votes, c.name.lower()))


async def sql_save_mvp_vote(match_id: MatchId, player_id: int, voter_key: str) -> None:
    await database.execute(
        query="""
            INSERT INTO mvp_votes (match_id, player_id, voter_key)
            VALUES (:match_id, :player_id, :voter_key)
            ON CONFLICT (match_id, voter_key) DO UPDATE SET player_id = EXCLUDED.player_id
        """,
        values={"match_id": match_id, "player_id": player_id, "voter_key": voter_key},
    )


def user_voter_key(user_id: int) -> str:
    return f"user:{user_id}"


async def voter_key_of_auth(auth: str) -> str:
    """Si el navegador está vinculado a una cuenta, vota como esa cuenta (un solo voto)."""
    user_id = await database.fetch_val(
        query="""
            SELECT pp.user_id FROM haxball_identities AS h
            JOIN player_profiles AS pp ON pp.id = h.profile_id
            WHERE h.auth = :auth
        """,
        values={"auth": auth},
    )
    if user_id is not None:
        return user_voter_key(user_id)
    return f"auth:{sha256(auth.encode()).hexdigest()}"
