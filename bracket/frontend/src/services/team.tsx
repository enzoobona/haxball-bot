import { awaitRequestAndHandleError, createAxios, handleRequestError } from './adapter';

export async function createTeam(
  tournament_id: number,
  name: string,
  active: boolean,
  player_ids: string[],
  style: Record<string, unknown> = {},
) {
  return createAxios()
    .post(`tournaments/${tournament_id}/teams`, {
      name,
      active,
      player_ids,
      ...style,
    })
    .catch((response: any) => handleRequestError(response));
}

export async function createTeams(tournament_id: number, names: string, active: boolean) {
  return createAxios()
    .post(`tournaments/${tournament_id}/teams_multi`, { names, active })
    .catch((response: any) => handleRequestError(response));
}

export async function deleteTeam(tournament_id: number, team_id: number) {
  await createAxios()
    .delete(`tournaments/${tournament_id}/teams/${team_id}`)
    .catch((response: any) => handleRequestError(response));
}

export async function updateTeam(
  tournament_id: number,
  team_id: number,
  name: string,
  active: boolean,
  player_ids: string[],
  style: Record<string, unknown> = {},
) {
  return awaitRequestAndHandleError(async (axios) =>
    axios.put(`tournaments/${tournament_id}/teams/${team_id}`, {
      name,
      active,
      player_ids,
      ...style,
    }),
  );
}

export async function importTeams(tournament_id: number, team_ids: number[]) {
  return createAxios()
    .post(`tournaments/${tournament_id}/reusable_teams`, { team_ids })
    .catch((response: any) => handleRequestError(response));
}

export async function uploadTeamLogo(tournament_id: number, team_id: number, file: File) {
  const data = new FormData();
  data.append('file', file, file.name);
  return createAxios()
    .post(`tournaments/${tournament_id}/teams/${team_id}/logo`, data)
    .catch((response: any) => handleRequestError(response));
}
