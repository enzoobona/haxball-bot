import { showNotification } from '@mantine/notifications';

import { MatchBody, MatchFinishBody, MatchCreateBodyFrontend, MatchRescheduleBody } from '@openapi';
import {
  awaitRequestAndHandleError,
  createAxios,
  handleRequestError,
  requestSucceeded,
} from './adapter';

export async function createMatch(tournament_id: number, match: MatchCreateBodyFrontend) {
  return createAxios()
    .post(`tournaments/${tournament_id}/matches`, match)
    .catch((response: any) => handleRequestError(response));
}

export async function deleteMatch(tournament_id: number, match_id: number) {
  return createAxios()
    .delete(`tournaments/${tournament_id}/matches/${match_id}`)
    .catch((response: any) => handleRequestError(response));
}

export async function updateMatch(tournament_id: number, match_id: number, match: MatchBody) {
  return createAxios()
    .put(`tournaments/${tournament_id}/matches/${match_id}`, match)
    .catch((response: any) => handleRequestError(response));
}

export async function rescheduleMatch(
  tournament_id: number,
  match_id: number,
  match: MatchRescheduleBody,
) {
  return createAxios()
    .post(`tournaments/${tournament_id}/matches/${match_id}/reschedule`, match)
    .catch((response: any) => handleRequestError(response))
    .then((response: any) => {
      if (response != null && response.status === 200) {
        showNotification({
          color: 'green',
          title: 'Successfully rescheduled match',
          message: '',
        });
      }
    });
}

export async function scheduleMatches(tournament_id: number) {
  return createAxios()
    .post(`tournaments/${tournament_id}/schedule_matches`)
    .catch((response: any) => handleRequestError(response));
}

/** Carga o corrige el resultado a mano. Devuelve false si el servidor lo rechazó. */
export async function setMatchResult(
  tournament_id: number,
  match_id: number,
  result: MatchFinishBody,
) {
  const response = await awaitRequestAndHandleError((axios) =>
    axios.put(`tournaments/${tournament_id}/matches/${match_id}/result`, result),
  );
  return requestSucceeded(response);
}

export async function resetMatchResult(tournament_id: number, match_id: number) {
  const response = await awaitRequestAndHandleError((axios) =>
    axios.post(`tournaments/${tournament_id}/matches/${match_id}/reset`, {}),
  );
  return requestSucceeded(response);
}
