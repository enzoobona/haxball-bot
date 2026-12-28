from collections.abc import Iterator
from contextlib import contextmanager
from enum import auto

import asyncpg  # type: ignore[import-untyped]
from fastapi import HTTPException
from starlette import status

from bracket.utils.types import EnumAutoStr


class UniqueIndex(EnumAutoStr):
    haxball_identities_auth_key = auto()
    haxball_link_codes_code_hash_key = auto()
    ix_players_tournament_profile = auto()
    ix_tournaments_dashboard_endpoint = auto()
    ix_users_email = auto()
    player_profiles_name_key_key = auto()
    player_profiles_user_id_key = auto()
    match_player_stats_match_id_player_id_key = auto()
    stage_item_inputs_stage_item_id_team_id_key = auto()
    stage_item_inputs_stage_item_id_winner_from_stage_item_id_w_key = auto()
    catalog_teams_club_id_name_key = auto()
    tournament_signups_tournament_id_profile_id_key = auto()
    prode_predictions_match_id_user_id_key = auto()
    mvp_votes_match_id_voter_key_key = auto()


class ForeignKey(EnumAutoStr):
    courts_tournament_id_fkey = auto()
    matches_stage_item_input1_id_fkey = auto()
    matches_stage_item_input2_id_fkey = auto()
    players_tournament_id_fkey = auto()
    stage_item_inputs_team_id_fkey = auto()
    stages_tournament_id_fkey = auto()
    teams_tournament_id_fkey = auto()
    tournaments_club_id_fkey = auto()
    rankings_tournament_id_fkey = auto()


unique_index_violation_error_lookup = {
    UniqueIndex.prode_predictions_match_id_user_id_key: "You already predicted this match",
    UniqueIndex.mvp_votes_match_id_voter_key_key: "You already voted in this match",
    UniqueIndex.catalog_teams_club_id_name_key: "This team is already in the catalog",
    UniqueIndex.tournament_signups_tournament_id_profile_id_key: "You are already signed up",
    UniqueIndex.haxball_link_codes_code_hash_key: (
        "This link code is already in use, please generate a new one"
    ),
    UniqueIndex.haxball_identities_auth_key: (
        "This Haxball browser is already linked to a player"
    ),
    UniqueIndex.ix_players_tournament_profile: (
        "This player profile is already linked to another player of this tournament"
    ),
    UniqueIndex.player_profiles_name_key_key: "This player name is already taken",
    UniqueIndex.player_profiles_user_id_key: "This user already has a player profile",
    UniqueIndex.ix_tournaments_dashboard_endpoint: "This dashboard link is already taken",
    UniqueIndex.ix_users_email: "This email is already taken",
    UniqueIndex.match_player_stats_match_id_player_id_key: (
        "The stats of this player were already recorded for this match"
    ),
    UniqueIndex.stage_item_inputs_stage_item_id_team_id_key: (
        "This team is already assigned to another stage item"
    ),
    UniqueIndex.stage_item_inputs_stage_item_id_winner_from_stage_item_id_w_key: (
        "This stage item winner is already assigned to another stage item"
    ),
}


foreign_key_violation_error_lookup = {
    ForeignKey.courts_tournament_id_fkey: "This tournament still has courts, delete those first",
    ForeignKey.matches_stage_item_input1_id_fkey: "This team is still part of matches",
    ForeignKey.matches_stage_item_input2_id_fkey: "This team is still part of matches",
    ForeignKey.players_tournament_id_fkey: "This tournament still has players, delete those first",
    ForeignKey.stage_item_inputs_team_id_fkey: "Invalid team as input to this stage item",
    ForeignKey.stages_tournament_id_fkey: "This tournament still has stages, delete those first",
    ForeignKey.teams_tournament_id_fkey: "This tournament still has teams, delete those first",
    ForeignKey.tournaments_club_id_fkey: "This club still has tournaments, delete those first",
    ForeignKey.rankings_tournament_id_fkey: (
        "This tournament still has rankings, delete those first"
    ),
}


@contextmanager
def check_unique_constraint_violation(expected_violations: set[UniqueIndex]) -> Iterator[None]:
    try:
        yield
    except asyncpg.exceptions.UniqueViolationError as exc:
        constraint_name = exc.as_dict()["constraint_name"]
        assert constraint_name, "UniqueViolationError occurred but no constraint_name defined"
        assert constraint_name in UniqueIndex.values(), "Unknown UniqueViolationError occurred"
        constraint = UniqueIndex(constraint_name)

        if (
            constraint not in unique_index_violation_error_lookup
            or constraint not in expected_violations
        ):
            raise exc

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=unique_index_violation_error_lookup[constraint],
        ) from exc


@contextmanager
def check_foreign_key_violation(expected_violations: set[ForeignKey]) -> Iterator[None]:
    try:
        yield
    except asyncpg.exceptions.ForeignKeyViolationError as exc:
        constraint_name = exc.as_dict()["constraint_name"]
        assert constraint_name, "ForeignKeyViolationError occurred but no constraint_name defined"
        assert constraint_name in ForeignKey.values(), (
            f"Unknown ForeignKeyViolationError occurred: {constraint_name}"
        )
        constraint = ForeignKey(constraint_name)

        if (
            constraint not in foreign_key_violation_error_lookup
            or constraint not in expected_violations
        ):
            raise exc

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=foreign_key_violation_error_lookup[constraint],
        ) from exc
