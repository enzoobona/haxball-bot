import useSWR, { SWRResponse } from 'swr';

import {
  LiveResponse,
  MvpResponse,
  MySignupResponse,
  PremieresResponse,
  ProdeResponse,
  SignupSettingsBody,
  SignupSettingsResponse,
  SignupStatusBody,
  SignupsResponse,
} from '@openapi';

import { awaitRequestAndHandleError, fetcher, requestSucceeded } from './adapter';
import { tokenPresent } from './local_storage';

export function getPremieres(): SWRResponse<PremieresResponse> {
  return useSWR('premieres', fetcher, { refreshInterval: 30_000 });
}

export function getMySignup(tournamentId: number): SWRResponse<MySignupResponse> {
  return useSWR(tokenPresent() ? `tournaments/${tournamentId}/signups/me` : null, fetcher);
}

export function getSignups(tournamentId: number): SWRResponse<SignupsResponse> {
  return useSWR(`tournaments/${tournamentId}/signups`, fetcher, { refreshInterval: 15_000 });
}

export function getSignupSettings(tournamentId: number): SWRResponse<SignupSettingsResponse> {
  return useSWR(`tournaments/${tournamentId}/signup_settings`, fetcher, {
    revalidateOnFocus: false,
  });
}

export function getProde(tournamentId: number): SWRResponse<ProdeResponse> {
  return useSWR(`tournaments/${tournamentId}/prode`, fetcher, { refreshInterval: 15_000 });
}

export function getMvp(tournamentId: number): SWRResponse<MvpResponse> {
  return useSWR(`tournaments/${tournamentId}/mvp`, fetcher, { refreshInterval: 10_000 });
}

/** Devuelve true si salió bien; el error ya se le muestra al usuario. */
async function send(method: 'post' | 'put' | 'delete', url: string, body?: object) {
  const response = await awaitRequestAndHandleError((axios) =>
    axios.request({ method, url, data: body }),
  );
  return requestSucceeded(response);
}

export function signUp(tournamentId: number) {
  return send('post', `tournaments/${tournamentId}/signups`);
}

export function cancelSignup(tournamentId: number) {
  return send('delete', `tournaments/${tournamentId}/signups/me`);
}

export function saveSignupSettings(tournamentId: number, body: SignupSettingsBody) {
  return send('put', `tournaments/${tournamentId}/signup_settings`, body);
}

export function setSignupStatus(tournamentId: number, signupId: number, body: SignupStatusBody) {
  return send('put', `tournaments/${tournamentId}/signups/${signupId}`, body);
}

export function savePrediction(
  tournamentId: number,
  matchId: number,
  score1: number,
  score2: number,
) {
  return send('put', `tournaments/${tournamentId}/matches/${matchId}/prediction`, {
    score1,
    score2,
  });
}

export function voteMvp(tournamentId: number, matchId: number, playerId: number) {
  return send('put', `tournaments/${tournamentId}/matches/${matchId}/mvp_vote`, {
    player_id: playerId,
  });
}

export function getLiveMatches(): SWRResponse<LiveResponse> {
  return useSWR('live', fetcher, { refreshInterval: 2000, dedupingInterval: 1000 });
}
