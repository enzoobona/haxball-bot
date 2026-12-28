"""Puntaje del prode."""

EXACT_POINTS = 3
OUTCOME_POINTS = 1


def _outcome(score1: int, score2: int) -> int:
    return (score1 > score2) - (score1 < score2)


def prediction_points(predicted1: int, predicted2: int, score1: int, score2: int) -> int:
    """3 puntos por el resultado exacto; 1 por acertar quién gana o el empate."""
    if (predicted1, predicted2) == (score1, score2):
        return EXACT_POINTS
    if _outcome(predicted1, predicted2) == _outcome(score1, score2):
        return OUTCOME_POINTS
    return 0
