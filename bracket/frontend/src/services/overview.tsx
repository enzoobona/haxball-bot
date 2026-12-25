import useSWR, { SWRResponse } from 'swr';

import { HomeResponse, TournamentOverviewResponse } from '@openapi';

import { createAxios, getBaseApiUrl } from './adapter';

const fetcher = (url: string) =>
  createAxios()
    .get(url)
    .then((res) => res.data);

export function getHome(): SWRResponse<HomeResponse> {
  return useSWR('home', fetcher, { refreshInterval: 60_000 });
}

export function getOverview(tournamentId: number): SWRResponse<TournamentOverviewResponse> {
  return useSWR(`tournaments/${tournamentId}/overview`, fetcher, { refreshInterval: 15_000 });
}

export function teamLogoUrl(logoPath?: string | null) {
  return logoPath ? `${getBaseApiUrl()}/static/team-logos/${logoPath}` : null;
}
