from decimal import Decimal
from itertools import product
from random import Random

from bracket.logic.ranking.standings import compute_standings
from bracket.logic.scheduling.groups_cup import (
    CUP_SIZES,
    cup_slots,
    cup_slots_with_thirds,
    draw_groups,
    validate_setup,
)
from bracket.models.db.match import MatchWithDetailsDefinitive
from bracket.models.db.stage_item_inputs import StageItemInputEmpty
from bracket.utils.dummy_records import DUMMY_MOCK_TIME


def order(results: list[tuple[int, int, int, int]], count: int = 4) -> list[int]:
    """`results`: (local, visitante, goles local, goles visitante). Puntos 3/1/0."""
    inputs = [StageItemInputEmpty(id=i, slot=i, tournament_id=1) for i in range(1, count + 1)]
    points = {i.id: Decimal(0) for i in inputs}
    matches = []
    for number, (a, b, score_a, score_b) in enumerate(results, start=1):
        points[a] += 3 if score_a > score_b else int(score_a == score_b)
        points[b] += 3 if score_b > score_a else int(score_a == score_b)
        matches.append(
            MatchWithDetailsDefinitive(
                id=number,
                created=DUMMY_MOCK_TIME,
                duration_minutes=10,
                margin_minutes=0,
                round_id=1,
                stage_item_input1_score=score_a,
                stage_item_input2_score=score_b,
                stage_item_input1_conflict=False,
                stage_item_input2_conflict=False,
                played=True,
                stage_item_input1=inputs[a - 1],
                stage_item_input2=inputs[b - 1],
            )
        )
    return [row.stage_item_input_id for row in compute_standings(inputs, matches, points)]


def test_goal_difference_then_goals_for() -> None:
    assert order([(1, 3, 1, 0), (2, 4, 3, 0)]) == [2, 1, 3, 4]
    assert order([(1, 3, 1, 0), (2, 4, 3, 2)]) == [2, 1, 4, 3]


def test_head_to_head() -> None:
    # 1 y 2 quedan iguales en puntos, DG y goles; 2 le ganó a 1.
    results = [(2, 1, 1, 0), (1, 3, 2, 1), (3, 2, 2, 1)]
    ranked = order(results)
    assert ranked.index(2) < ranked.index(1)


def test_full_tie_uses_slot() -> None:
    assert order([(1, 2, 1, 1)], count=2) == [1, 2]
    assert order([], count=3) == [1, 2, 3]


def test_every_valid_cup_avoids_same_group_first_round() -> None:
    checked = 0
    for groups, qualifiers in product(range(2, 17), range(1, 9)):
        for thirds in range(groups):
            if groups * qualifiers + thirds not in CUP_SIZES:
                continue
            slots = cup_slots(groups, qualifiers, thirds)
            third_groups = Random(checked).sample(range(groups), thirds)
            filled = cup_slots_with_thirds(groups, qualifiers, third_groups)
            expected = {(g, p) for g in range(groups) for p in range(1, qualifiers + 1)}
            assert expected <= set(slots)
            assert set(filled) == expected | {(g, qualifiers + 1) for g in third_groups}
            # Con 2 en la copa es la final: ahí pueden ser del mismo grupo.
            assert all(
                a.group is None or a.group != b.group for a, b in zip(filled[::2], filled[1::2])
            )
            checked += 1
    assert checked > 20


def test_draw_and_validation() -> None:
    groups = draw_groups(list(range(11)), 3, Random(1))
    assert sorted(len(g) for g in groups) == [3, 4, 4]
    assert sorted(x for g in groups for x in g) == list(range(11))
    assert validate_setup(12, 4, 2, 0) is None
    assert validate_setup(12, 3, 2, 2) is None
    assert validate_setup(12, 3, 2, 0) is not None  # 6 no es potencia de 2
    assert validate_setup(5, 4, 1, 0) is not None  # grupos de 1
