from heliclockter import datetime_utc

from bracket.logic.tournament_profiles import plan_profiles_for_tournament
from bracket.models.db.player import Player
from bracket.models.db.profile import PlayerProfile
from bracket.utils.id_types import PlayerId, PlayerProfileId, UserId

NOW = datetime_utc.now()


def _profile(profile_id: int, name: str) -> PlayerProfile:
    return PlayerProfile(
        id=PlayerProfileId(profile_id),
        user_id=UserId(profile_id),
        name=name,
        name_key=name.strip().lower(),
        created=NOW,
    )


def _player(player_id: int, name: str, profile_id: int | None = None) -> Player:
    return Player(
        id=PlayerId(player_id),
        active=True,
        name=name,
        created=NOW,
        tournament_id=1,
        profile_id=PlayerProfileId(profile_id) if profile_id is not None else None,
    )


def test_new_profiles_are_inserted() -> None:
    plan = plan_profiles_for_tournament([], [_profile(1, "messi"), _profile(2, "dibu")])

    assert [profile.id for profile in plan.to_insert] == [1, 2]
    assert plan.to_link == []
    assert plan.skipped == []


def test_profile_already_in_tournament_is_skipped() -> None:
    existing = [_player(10, "messi", profile_id=1)]
    plan = plan_profiles_for_tournament(existing, [_profile(1, "messi")])

    assert plan.to_insert == []
    assert [profile.id for profile in plan.skipped] == [1]


def test_manual_row_with_same_name_is_linked_not_duplicated() -> None:
    plan = plan_profiles_for_tournament([_player(10, "  Messi ")], [_profile(1, "messi")])

    assert plan.to_insert == []
    assert [(player_id, profile.id) for player_id, profile in plan.to_link] == [(10, 1)]


def test_repeated_profile_ids_are_counted_once() -> None:
    plan = plan_profiles_for_tournament([], [_profile(1, "messi"), _profile(1, "messi")])

    assert len(plan.to_insert) == 1
