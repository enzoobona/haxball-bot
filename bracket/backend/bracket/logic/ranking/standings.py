"""
Orden de la tabla: puntos, diferencia de gol, goles a favor y partido entre sí.

Es la única implementación: la usan la tabla (campo `standings` de cada fase) y la
clasificación a la fase siguiente.
"""

from collections.abc import Iterable, Mapping
from decimal import Decimal
from itertools import groupby

from bracket.models.db.match import MatchWithDetailsDefinitive
from bracket.models.db.stage_item_inputs import StageItemInput, StandingRow
from bracket.utils.id_types import StageItemInputId


def _tally(
    ids: Iterable[StageItemInputId], matches: list[MatchWithDetailsDefinitive]
) -> dict[StageItemInputId, list[int]]:
    """Por participante: [puntos 3/1/0, goles a favor, goles en contra, jugados]."""
    result = {id_: [0, 0, 0, 0] for id_ in ids}
    for match in matches:
        id1, id2 = match.stage_item_input1.id, match.stage_item_input2.id
        score1, score2 = match.stage_item_input1_score, match.stage_item_input2_score
        for id_, scored, conceded in ((id1, score1, score2), (id2, score2, score1)):
            if id_ in result:
                row = result[id_]
                row[0] += 3 if scored > conceded else int(scored == conceded)
                row[1] += scored
                row[2] += conceded
                row[3] += 1
    return result


def _head_to_head(
    tied: list[StageItemInputId],
    matches: list[MatchWithDetailsDefinitive],
    slots: Mapping[StageItemInputId, int],
) -> list[StageItemInputId]:
    """Mini tabla solo con los partidos entre los empatados."""
    if len(tied) < 2:
        return tied

    among = [
        m for m in matches if m.stage_item_input1.id in tied and m.stage_item_input2.id in tied
    ]
    tally = _tally(tied, among)

    def key(id_: StageItemInputId) -> tuple[int, int, int]:
        points, scored, conceded, _ = tally[id_]
        return points, scored - conceded, scored

    groups = [list(g) for _, g in groupby(sorted(tied, key=key, reverse=True), key=key)]
    if len(groups) == 1:
        # Empate total: queda el orden de los lugares (en grupos + copa salen de un sorteo).
        return sorted(tied, key=lambda id_: slots[id_])

    return [id_ for group in groups for id_ in _head_to_head(group, matches, slots)]


def compute_standings(
    inputs: list[StageItemInput],
    matches: list[MatchWithDetailsDefinitive],
    points: Mapping[StageItemInputId, Decimal] | None = None,
) -> list[StandingRow]:
    """
    `matches` son los partidos ya jugados. `points` permite pasar puntos recién calculados;
    si no, se usan los guardados en cada participante.
    """
    slots = {input_.id: input_.slot for input_ in inputs}
    points_by_id = {
        input_.id: points.get(input_.id, Decimal(0)) if points is not None else input_.points
        for input_ in inputs
    }
    tally = _tally(slots, matches)

    def key(id_: StageItemInputId) -> tuple[Decimal, int, int]:
        _, scored, conceded, _ = tally[id_]
        return points_by_id[id_], scored - conceded, scored

    ordered = [
        id_
        for _, group in groupby(sorted(slots, key=key, reverse=True), key=key)
        for id_ in _head_to_head(list(group), matches, slots)
    ]
    return [
        StandingRow(
            stage_item_input_id=id_,
            position=position,
            played=tally[id_][3],
            points=points_by_id[id_],
            goals_for=tally[id_][1],
            goals_against=tally[id_][2],
            goal_difference=tally[id_][1] - tally[id_][2],
        )
        for position, id_ in enumerate(ordered, start=1)
    ]
