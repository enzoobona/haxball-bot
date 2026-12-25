import useSWR, { SWRResponse } from 'swr';

import { LeaderboardResponse } from '@openapi';

import { createAxios } from './adapter';

// TODO: usar el tipo generado cuando se regenere el cliente OpenAPI.
export interface LeaderboardTournamentsResponse {
  data: { id: number; name: string }[];
}

const fetcher = (url: string) =>
  createAxios()
    .get(url)
    .then((res) => res.data);

export function getLeaderboard(tournamentId: number | null): SWRResponse<LeaderboardResponse> {
  const query = tournamentId != null ? `?tournament_id=${tournamentId}` : '';
  return useSWR(`leaderboard${query}`, fetcher, { keepPreviousData: true });
}

export function getLeaderboardTournaments(): SWRResponse<LeaderboardTournamentsResponse> {
  return useSWR('leaderboard/tournaments', fetcher);
}
