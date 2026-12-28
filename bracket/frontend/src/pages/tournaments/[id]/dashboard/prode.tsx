import { Alert, Badge, Button, Group, NumberInput, Paper, Stack, Table, Text } from '@mantine/core';
import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { DashboardShell, getTournamentHeadTitle } from '@components/dashboard/layout';
import MvpVoting from '@components/public/mvp_voting';
import { EmptyState, Section } from '@components/shared/section';
import { TeamCrest } from '@components/shared/team_crest';
import { DateTime } from '@components/utils/datetime';
import RequestErrorAlert from '@components/utils/error_alert';
import PreloadLink from '@components/utils/link';
import { TableSkeletonTwoColumns } from '@components/utils/skeletons';
import { setTitle } from '@components/utils/util';
import { ProdeMatch, ProdeRow, TeamSummary, Tournament } from '@openapi';
import { getTournamentResponseByEndpointName } from '@services/dashboard';
import { getProde, savePrediction } from '@services/fan';
import { tokenPresent } from '@services/local_storage';

function TeamLine({
  team,
  value,
  onChange,
  disabled,
}: {
  team: TeamSummary;
  value: number | string;
  onChange: (value: number | string) => void;
  disabled: boolean;
}) {
  return (
    <Group justify="space-between" wrap="nowrap">
      <Group gap="sm" wrap="nowrap" style={{ minWidth: 0 }}>
        <TeamCrest name={team.name} emoji={team.emoji} logoPath={team.logo_path} size={32} />
        <Text fw={700} style={{ overflowWrap: 'anywhere' }}>
          {team.name}
        </Text>
      </Group>
      <NumberInput
        w={80}
        style={{ flexShrink: 0 }}
        size="md"
        min={0}
        max={99}
        allowDecimal={false}
        aria-label={team.name}
        inputMode="numeric"
        value={value}
        onChange={onChange}
        disabled={disabled}
      />
    </Group>
  );
}

function PredictionCard({
  tournamentId,
  match,
  onSaved,
}: {
  tournamentId: number;
  match: ProdeMatch;
  onSaved: () => Promise<any>;
}) {
  const { t } = useTranslation();
  const logged = tokenPresent();
  const [score1, setScore1] = useState<number | string>(match.my_score1 ?? '');
  const [score2, setScore2] = useState<number | string>(match.my_score2 ?? '');
  const [loading, setLoading] = useState(false);
  const unchanged = score1 === match.my_score1 && score2 === match.my_score2;

  return (
    <Paper withBorder radius="lg" p="md">
      <Stack gap="sm">
        {match.start_time ? (
          <Text size="sm" c="dimmed">
            {t('prode_closes')} <DateTime datetime={match.start_time} />
          </Text>
        ) : null}
        <TeamLine team={match.team1} value={score1} onChange={setScore1} disabled={!logged} />
        <TeamLine team={match.team2} value={score2} onChange={setScore2} disabled={!logged} />
        {logged ? (
          <Button
            loading={loading}
            disabled={score1 === '' || score2 === '' || unchanged}
            onClick={async () => {
              setLoading(true);
              await savePrediction(tournamentId, match.match_id, Number(score1), Number(score2));
              await onSaved();
              setLoading(false);
            }}
          >
            {unchanged && match.my_score1 != null ? t('prode_saved') : t('prode_save')}
          </Button>
        ) : null}
      </Stack>
    </Paper>
  );
}

function ClosedMatch({ match }: { match: ProdeMatch }) {
  const { t } = useTranslation();
  return (
    <Paper withBorder radius="md" p="sm">
      <Group justify="space-between" gap="xs">
        <Text fw={700}>
          {match.team1.name} {match.played ? `${match.score1} - ${match.score2}` : 'vs'}{' '}
          {match.team2.name}
        </Text>
        <Group gap="xs">
          {match.my_score1 != null ? (
            <Text size="sm" c="dimmed">
              {t('prode_yours', { score: `${match.my_score1} - ${match.my_score2}` })}
            </Text>
          ) : null}
          {match.played ? null : <Badge variant="light">{t('prode_playing')}</Badge>}
          {match.my_points != null ? (
            <Badge color={match.my_points > 0 ? 'green' : 'gray'}>
              {t('prode_points', { count: match.my_points })}
            </Badge>
          ) : null}
        </Group>
      </Group>
    </Paper>
  );
}

function Ranking({ rows }: { rows: ProdeRow[] }) {
  const { t } = useTranslation();
  if (rows.length === 0) return <EmptyState message={t('prode_ranking_empty')} />;

  return (
    <Table verticalSpacing="sm" highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>#</Table.Th>
          <Table.Th>{t('leaderboard_player')}</Table.Th>
          <Table.Th ta="right">{t('prode_exact')}</Table.Th>
          <Table.Th ta="right">{t('prode_total')}</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {rows.map((row, index) => (
          <Table.Tr
            key={`${row.name}-${index}`}
            bg={row.is_me ? 'var(--mantine-primary-color-light)' : undefined}
          >
            <Table.Td>{index + 1}</Table.Td>
            <Table.Td fw={700} style={{ overflowWrap: 'anywhere' }}>
              {row.name}
            </Table.Td>
            <Table.Td ta="right">{row.exact}</Table.Td>
            <Table.Td ta="right" fw={700}>
              {row.points}
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}

function Prode({ tournament }: { tournament: Tournament }) {
  const { t } = useTranslation();
  const swr = getProde(tournament.id);
  const prode = swr.data?.data;

  if (prode == null) {
    return swr.error ? <RequestErrorAlert error={swr.error} /> : <TableSkeletonTwoColumns />;
  }

  const matches = prode.matches ?? [];
  const open = matches.filter((match) => match.open);
  const closed = matches.filter((match) => !match.open);

  return (
    <Stack gap="xl">
      <MvpVoting tournamentId={tournament.id} />

      <Section title={t('prode_open_title')}>
        <Text c="dimmed">{t('prode_rules')}</Text>
        {tokenPresent() ? null : (
          <Alert>
            <Group justify="space-between">
              <Text>{t('prode_login_needed')}</Text>
              <Button component={PreloadLink} href="/login" size="sm">
                {t('public_login')}
              </Button>
            </Group>
          </Alert>
        )}
        {open.length === 0 ? <EmptyState message={t('prode_no_open')} /> : null}
        {open.map((match) => (
          <PredictionCard
            // Si la predicción guardada llega después, el formulario se vuelve a llenar.
            key={`${match.match_id}-${match.my_score1}-${match.my_score2}`}
            tournamentId={tournament.id}
            match={match}
            onSaved={swr.mutate}
          />
        ))}
      </Section>

      <Section title={t('prode_ranking_title')}>
        <Ranking rows={prode.ranking ?? []} />
      </Section>

      {closed.length > 0 ? (
        <Section title={t('prode_closed_title')}>
          {closed.map((match) => (
            <ClosedMatch key={match.match_id} match={match} />
          ))}
        </Section>
      ) : null}
    </Stack>
  );
}

export default function DashboardProdePage() {
  const tournamentDataFull = getTournamentResponseByEndpointName();
  if (React.isValidElement(tournamentDataFull)) return tournamentDataFull;
  const tournament = tournamentDataFull as Tournament;

  setTitle(getTournamentHeadTitle(tournament));

  return (
    <DashboardShell tournamentData={tournament}>
      <Prode tournament={tournament} />
    </DashboardShell>
  );
}
