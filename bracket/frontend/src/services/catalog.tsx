import useSWR, { SWRResponse } from 'swr';

import { CatalogTeamBody, CatalogTeamsResponse } from '@openapi';

import { createAxios, handleRequestError } from './adapter';

const fetcher = (url: string) =>
  createAxios()
    .get(url)
    .then((res) => res.data);

export function getCatalogTeams(): SWRResponse<CatalogTeamsResponse> {
  return useSWR('catalog_teams', fetcher);
}

export function getAvailableCatalogTeams(tournamentId: number): SWRResponse<CatalogTeamsResponse> {
  return useSWR(`tournaments/${tournamentId}/catalog_teams`, fetcher);
}

export async function saveCatalogTeam(
  id: number | null,
  body: CatalogTeamBody,
  image: File | null,
) {
  const request =
    id == null
      ? createAxios().post('catalog_teams', body)
      : createAxios().put(`catalog_teams/${id}`, body);
  const response = await request.catch((error: any) => handleRequestError(error));
  if (response == null || image == null) return response;

  const data = new FormData();
  data.append('file', image, image.name);
  return createAxios()
    .post(`catalog_teams/${response.data.data.id}/image`, data)
    .catch((error: any) => handleRequestError(error));
}

export async function deleteCatalogTeam(id: number) {
  return createAxios()
    .delete(`catalog_teams/${id}`)
    .catch((error: any) => handleRequestError(error));
}

export async function importTournamentTeams() {
  return createAxios()
    .post('import_tournament_teams')
    .catch((error: any) => handleRequestError(error));
}

export async function addCatalogTeams(tournamentId: number, ids: number[]) {
  return createAxios()
    .post(`tournaments/${tournamentId}/catalog_teams`, { catalog_team_ids: ids })
    .catch((error: any) => handleRequestError(error));
}
