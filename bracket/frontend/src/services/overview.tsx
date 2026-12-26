import useSWR, { SWRResponse } from 'swr';

import { HomeResponse, TournamentOverviewResponse, TournamentResultResponse } from '@openapi';

import { createAxios } from './adapter';

const fetcher = (url: string) =>
  createAxios()
    .get(url)
    .then((res) => res.data);

export function getHome(): SWRResponse<HomeResponse> {
  return useSWR('home', fetcher, { refreshInterval: 60_000 });
}

export function getResult(tournamentId: number): SWRResponse<TournamentResultResponse> {
  return useSWR(`tournaments/${tournamentId}/result`, fetcher, { refreshInterval: 10_000 });
}

export function getOverview(tournamentId: number): SWRResponse<TournamentOverviewResponse> {
  return useSWR(`tournaments/${tournamentId}/overview`, fetcher, { refreshInterval: 15_000 });
}
