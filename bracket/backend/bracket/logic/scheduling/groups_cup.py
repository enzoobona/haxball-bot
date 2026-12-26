"""Grupos + copa: sorteo de grupos, cruces de la copa y mejores terceros. Sin base de datos."""

from collections.abc import Sequence
from itertools import combinations
from random import Random
from typing import NamedTuple

from bracket.models.db.stage_item_inputs import StandingRow

CUP_SIZES = (2, 4, 8, 16, 32)


class Slot(NamedTuple):
    """Lugar de la copa: `position` del grupo `group` (None = tercero todavía sin definir)."""

    group: int | None
    position: int


def validate_setup(
    team_count: int, group_count: int, qualifiers_per_group: int, best_thirds: int
) -> str | None:
    smallest = team_count // group_count
    if smallest < 2:
        return "Cada grupo necesita al menos 2 equipos"
    if qualifiers_per_group > smallest:
        return "Clasifican más equipos de los que tiene el grupo más chico"
    if best_thirds > 0:
        if best_thirds >= group_count:
            return "Los mejores terceros tienen que ser menos que la cantidad de grupos"
        if qualifiers_per_group + 1 > smallest:
            return "Hay grupos sin equipos suficientes para tener mejores terceros"
    cup_size = group_count * qualifiers_per_group + best_thirds
    if cup_size not in CUP_SIZES:
        return f"A la copa tienen que pasar 2, 4, 8, 16 o 32 equipos (ahora pasan {cup_size})"
    return None


def draw_groups[T](items: Sequence[T], group_count: int, rng: Random) -> list[list[T]]:
    """Sorteo al azar. Los tamaños de los grupos difieren como mucho en 1."""
    shuffled = list(items)
    rng.shuffle(shuffled)
    return [shuffled[i::group_count] for i in range(group_count)]


def _seed_order(size: int) -> list[int]:
    """Orden clásico de una llave: para 8 es 0,7,3,4,1,6,2,5 (el 1 y el 2 solo en la final)."""
    order = [0]
    while len(order) < size:
        total = len(order) * 2
        order = [seed for s in order for seed in (s, total - 1 - s)]
    return order


def _cost(slots: list[Slot]) -> int:
    """Penaliza que dos del mismo grupo se crucen; cuanto antes, mucho peor."""
    rounds = len(slots).bit_length() - 1
    return sum(
        100 ** (rounds - (i ^ j).bit_length())
        for i, j in combinations(range(len(slots)), 2)
        if slots[i].group is not None and slots[i].group == slots[j].group
    )


def _separate_groups(slots: list[Slot], movable_positions: set[int]) -> list[Slot]:
    """Intercambia lugares de igual posición (1º con 1º, etc.) mientras mejore el cuadro."""
    best, best_cost = list(slots), _cost(slots)
    improved = True
    while improved:
        improved = False
        for i, j in combinations(range(len(best)), 2):
            if best[i].position != best[j].position or best[i].position not in movable_positions:
                continue
            candidate = list(best)
            candidate[i], candidate[j] = candidate[j], candidate[i]
            if (cost := _cost(candidate)) < best_cost:
                best, best_cost, improved = candidate, cost, True
    return best


def cup_slots(group_count: int, qualifiers_per_group: int, best_thirds: int) -> list[Slot]:
    """Lugares de la copa en orden: se juegan de a pares (0-1, 2-3, ...)."""
    seeds = [
        Slot(group, position)
        for position in range(1, qualifiers_per_group + 1)
        for group in (range(group_count) if position % 2 else reversed(range(group_count)))
    ]
    seeds += [Slot(None, qualifiers_per_group + 1)] * best_thirds
    slots = [seeds[seed] for seed in _seed_order(len(seeds))]
    return _separate_groups(slots, set(range(1, qualifiers_per_group + 1)))


def cup_slots_with_thirds(
    group_count: int, qualifiers_per_group: int, third_groups: list[int]
) -> list[Slot]:
    """Completa la copa con los mejores terceros (`third_groups`, del mejor al peor)."""
    position = qualifiers_per_group + 1
    slots = cup_slots(group_count, qualifiers_per_group, len(third_groups))
    seed_order = _seed_order(len(slots))
    empty = sorted((i for i, s in enumerate(slots) if s.group is None), key=seed_order.__getitem__)
    for index, group in zip(empty, third_groups, strict=True):
        slots[index] = Slot(group, position)

    slots = _separate_groups(slots, {position})
    # Solo si aún quedan dos del mismo grupo en la primera ronda se mueven los demás.
    if any(a.group == b.group for a, b in zip(slots[::2], slots[1::2], strict=True)):
        slots = _separate_groups(slots, set(range(1, position + 1)))
    return slots


def best_third_groups(rows: list[StandingRow], count: int) -> list[int]:
    """
    `rows[i]` es la fila del tercero del grupo i. Se compara por partido jugado, porque los
    grupos pueden tener distinta cantidad de equipos.
    """

    def key(group: int) -> tuple[float, float, float]:
        row = rows[group]
        played = max(row.played, 1)
        return float(row.points) / played, row.goal_difference / played, row.goals_for / played

    # El orden es estable: un empate total lo decide el orden de los grupos (sorteados).
    return sorted(range(len(rows)), key=key, reverse=True)[:count]
