import { StageWithStageItems, Tournament } from '@openapi';

export type TournamentPhase = 'upcoming' | 'groups' | 'cup' | 'finished';

export function getPhase(tournament: Tournament, stages?: StageWithStageItems[]): TournamentPhase {
  if (tournament.status === 'ARCHIVED') return 'finished';

  const items = (stages ?? []).flatMap((stage) => stage.stage_items);
  const matches = items.flatMap((item) =>
    item.rounds.flatMap((round) => round.matches.map((match) => ({ match, type: item.type }))),
  );
  const started = matches.some(({ match }) => match.played);
  if (!started && new Date(tournament.start_time).getTime() > Date.now()) return 'upcoming';

  const groupsPending = matches.some(
    ({ match, type }) => type !== 'SINGLE_ELIMINATION' && !match.played,
  );
  const hasCup = items.some((item) => item.type === 'SINGLE_ELIMINATION');
  return groupsPending || !hasCup ? 'groups' : 'cup';
}
