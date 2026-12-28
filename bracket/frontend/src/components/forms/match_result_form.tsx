import { Alert, Button, Checkbox, Group, NumberInput, Stack, Table, Text } from '@mantine/core';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { mutate } from 'swr';

import { FullTeamWithPlayers, MatchWithDetails } from '@openapi';
import { MatchPlayerStatsRow, getMatchPlayerStats, getTeams } from '@services/adapter';
import { resetMatchResult, setMatchResult } from '@services/match';

interface PlayerLine {
  playerId: number;
  teamId: number;
  name: string;
  played: boolean;
  goals: number;
  assists: number;
}

// El plantel de cada equipo más quienes figuren en las estadísticas (suplentes).
function buildLines(teams: FullTeamWithPlayers[], stats: MatchPlayerStatsRow[]): PlayerLine[] {
  const lines = new Map<number, PlayerLine>();
  teams.forEach((team) =>
    team.players.forEach((player) =>
      lines.set(player.id, {
        playerId: player.id,
        teamId: team.id,
        name: player.name,
        // Sin estadísticas cargadas se asume que jugó todo el plantel.
        played: stats.length === 0,
        goals: 0,
        assists: 0,
      }),
    ),
  );
  stats.forEach((row) =>
    lines.set(row.player_id, {
      playerId: row.player_id,
      teamId: row.team_id,
      name: row.player_name,
      played: true,
      goals: row.goals,
      assists: row.assists,
    }),
  );
  return [...lines.values()];
}

function ResultFields({
  tournamentId,
  match,
  teams,
  stats,
  onDone,
}: {
  tournamentId: number;
  match: MatchWithDetails;
  teams: FullTeamWithPlayers[];
  stats: MatchPlayerStatsRow[];
  onDone: () => Promise<void>;
}) {
  const { t } = useTranslation();
  const [score1, setScore1] = useState<number | string>(
    match.played ? match.stage_item_input1_score : '',
  );
  const [score2, setScore2] = useState<number | string>(
    match.played ? match.stage_item_input2_score : '',
  );
  const [lines, setLines] = useState(() => buildLines(teams, stats));
  const [saving, setSaving] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);

  function change(playerId: number, values: Partial<PlayerLine>) {
    setLines((current) =>
      current.map((line) => (line.playerId === playerId ? { ...line, ...values } : line)),
    );
  }

  async function run(action: () => Promise<boolean>) {
    setSaving(true);
    if (await action()) {
      await mutate(`tournaments/${tournamentId}/matches/${match.id}/player_stats`);
      await onDone();
    }
    setSaving(false);
  }

  const sides = [
    { team: teams[0], score: score1, setScore: setScore1 },
    { team: teams[1], score: score2, setScore: setScore2 },
  ];

  return (
    <Stack gap="lg">
      {sides.map(({ team, score, setScore }) => {
        const roster = lines.filter((line) => line.teamId === team.id);
        return (
          <Stack key={team.id} gap="xs">
            <NumberInput
              label={`${t('score_of_label')} ${team.name}`}
              size="md"
              min={0}
              max={999}
              allowDecimal={false}
              value={score}
              onChange={setScore}
            />
            {roster.length === 0 ? (
              <Text size="sm" c="dimmed">
                {t('result_no_players')}
              </Text>
            ) : (
              <Table verticalSpacing={4} horizontalSpacing={4}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>{t('result_played_column')}</Table.Th>
                    <Table.Th w={80}>{t('player_stat_goals')}</Table.Th>
                    <Table.Th w={80}>{t('player_stat_assists')}</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {roster.map((line) => (
                    <Table.Tr key={line.playerId}>
                      <Table.Td>
                        <Checkbox
                          label={line.name}
                          checked={line.played}
                          onChange={(event) =>
                            change(line.playerId, { played: event.currentTarget.checked })
                          }
                        />
                      </Table.Td>
                      {(['goals', 'assists'] as const).map((field) => (
                        <Table.Td key={field}>
                          <NumberInput
                            aria-label={`${line.name}: ${t(`player_stat_${field}`)}`}
                            min={0}
                            max={999}
                            allowDecimal={false}
                            disabled={!line.played}
                            value={line[field]}
                            onChange={(value) =>
                              change(line.playerId, { [field]: Number(value) || 0 })
                            }
                          />
                        </Table.Td>
                      ))}
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            )}
          </Stack>
        );
      })}

      <Button
        size="md"
        loading={saving}
        disabled={score1 === '' || score2 === ''}
        onClick={() =>
          run(() =>
            setMatchResult(tournamentId, match.id, {
              stage_item_input1_score: Number(score1),
              stage_item_input2_score: Number(score2),
              player_stats: lines
                .filter((line) => line.played)
                .map((line) => ({
                  player_id: line.playerId,
                  team_id: line.teamId,
                  goals: line.goals,
                  assists: line.assists,
                })),
            }),
          )
        }
      >
        {match.played ? t('result_correct_button') : t('result_save_button')}
      </Button>

      {match.played ? (
        confirmReset ? (
          <Alert color="red" title={t('result_reset_question')}>
            <Group gap="sm" mt="xs">
              <Button
                color="red"
                loading={saving}
                onClick={() => run(() => resetMatchResult(tournamentId, match.id))}
              >
                {t('result_reset_confirm')}
              </Button>
              <Button variant="default" onClick={() => setConfirmReset(false)}>
                {t('player_cancel')}
              </Button>
            </Group>
          </Alert>
        ) : (
          <Button variant="subtle" color="red" onClick={() => setConfirmReset(true)}>
            {t('result_reset_button')}
          </Button>
        )
      ) : null}
    </Stack>
  );
}

export default function MatchResultForm({
  tournamentId,
  match,
  onDone,
}: {
  tournamentId: number;
  match: MatchWithDetails;
  onDone: () => Promise<void>;
}) {
  const { t } = useTranslation();
  const swrTeams = getTeams(tournamentId);
  const swrStats = getMatchPlayerStats(tournamentId, match.id);
  // El formulario se llena una sola vez: hay que esperar datos frescos, no los de la caché.
  const [ready, setReady] = useState(false);
  const loading =
    swrTeams.data == null ||
    swrStats.data == null ||
    swrTeams.isValidating ||
    swrStats.isValidating;

  useEffect(() => {
    if (!loading) setReady(true);
  }, [loading]);

  const teamIds = [match.stage_item_input1, match.stage_item_input2].map((input) =>
    input != null && 'team_id' in input ? input.team_id : null,
  );
  if (teamIds.some((id) => id == null)) {
    return <Alert color="gray">{t('result_no_teams')}</Alert>;
  }
  if (!ready || swrTeams.data == null || swrStats.data == null) return null;

  const allTeams = swrTeams.data.data.teams;
  const teams = teamIds.map((id) => allTeams.find((team) => team.id === id));
  if (teams.some((team) => team == null)) return null;

  return (
    <ResultFields
      tournamentId={tournamentId}
      match={match}
      teams={teams as FullTeamWithPlayers[]}
      stats={swrStats.data.data}
      onDone={onDone}
    />
  );
}
