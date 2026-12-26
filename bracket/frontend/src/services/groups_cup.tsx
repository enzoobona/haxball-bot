import useSWR, { SWRResponse } from 'swr';

import { GroupsCupBody, GroupsCupStatusResponse } from '@openapi';

import { createAxios, fetcher, handleRequestError } from './adapter';

export function getGroupsCup(tournament_id: number): SWRResponse<GroupsCupStatusResponse> {
  return useSWR(`tournaments/${tournament_id}/groups_cup`, fetcher);
}

export async function createGroupsCup(tournament_id: number, body: GroupsCupBody) {
  return createAxios()
    .post(`tournaments/${tournament_id}/groups_cup`, body)
    .catch((response: any) => handleRequestError(response));
}

export async function advanceGroupsCup(tournament_id: number) {
  return createAxios()
    .post(`tournaments/${tournament_id}/groups_cup/advance`)
    .catch((response: any) => handleRequestError(response));
}
