import { useParams } from 'react-router';

import { FullTeamWithPlayers } from '@openapi';

import { getTeamsLive, getTournamentByEndpointName } from './adapter';

// Equipos del torneo de la URL pública, por ID. Para las pantallas que solo reciben `team_id`.
export function useTeamLookup() {
  const { id: endpoint } = useParams();
  const tournament = getTournamentByEndpointName(endpoint ?? '').data?.data?.[0];
  const teams = getTeamsLive(tournament?.id ?? null).data?.data?.teams ?? [];
  return new Map<number, FullTeamWithPlayers>(teams.map((team) => [team.id, team]));
}
