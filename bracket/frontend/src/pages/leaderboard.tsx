import { Container, Select, Stack, Table, Text, Title, UnstyledButton } from '@mantine/core';
import { IconArrowDown, IconArrowUp } from '@tabler/icons-react';
import { parseAsInteger, useQueryState } from 'nuqs';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import PublicLayout from '@components/public/public_layout';
import { EmptyState } from '@components/shared/section';
import RequestErrorAlert from '@components/utils/error_alert';
import { TableSkeletonSingleColumn } from '@components/utils/skeletons';
import { setTitle } from '@components/utils/util';
import { LeaderboardRow } from '@openapi';
import { getLeaderboard, getLeaderboardTournaments } from '@services/leaderboard';
import classes from './leaderboard.module.css';

type SortField = 'name' | 'titles' | 'played' | 'wins' | 'draws' | 'losses' | 'goals' | 'assists';

const COLUMNS: { field: SortField; short: string; full: string }[] = [
  { field: 'titles', short: 'leaderboard_titles', full: 'leaderboard_titles' },
  { field: 'played', short: 'stats_played_short', full: 'player_stat_matches' },
  { field: 'wins', short: 'leaderboard_wins_short', full: 'player_stat_wins' },
  { field: 'draws', short: 'leaderboard_draws_short', full: 'player_stat_draws' },
  { field: 'losses', short: 'leaderboard_losses_short', full: 'player_stat_losses' },
  { field: 'goals', short: 'player_stat_goals', full: 'player_stat_goals' },
  { field: 'assists', short: 'player_stat_assists', full: 'player_stat_assists' },
];

interface Sorting {
  field: SortField;
  ascending: boolean;
}

function sortRows(rows: LeaderboardRow[], { field, ascending }: Sorting) {
  // El backend ya devuelve el orden por goles, asistencias y nombre; `sort` es estable, así que
  // ese orden queda como desempate.
  return [...rows].sort((a, b) => {
    const difference =
      field === 'name' ? a.name.localeCompare(b.name) : (a[field] ?? 0) - (b[field] ?? 0);
    return ascending ? difference : -difference;
  });
}

function SortableHeader({
  field,
  label,
  title,
  sorting,
  onSort,
  className,
}: {
  field: SortField;
  label: string;
  title: string;
  sorting: Sorting;
  onSort: (field: SortField) => void;
  className?: string;
}) {
  const active = sorting.field === field;
  const Icon = sorting.ascending ? IconArrowUp : IconArrowDown;

  return (
    <Table.Th
      className={`${classes.header} ${className ?? ''}`}
      aria-sort={active ? (sorting.ascending ? 'ascending' : 'descending') : undefined}
    >
      <UnstyledButton className={classes.sort} title={title} onClick={() => onSort(field)}>
        {label}
        {active ? <Icon size={14} aria-hidden /> : null}
      </UnstyledButton>
    </Table.Th>
  );
}

function LeaderboardTable({ rows }: { rows: LeaderboardRow[] }) {
  const { t } = useTranslation();
  const [sorting, setSorting] = useState<Sorting>({ field: 'goals', ascending: false });

  // Los números arrancan de mayor a menor y los nombres de la A a la Z.
  const onSort = (field: SortField) =>
    setSorting((current) => ({
      field,
      ascending: current.field === field ? !current.ascending : field === 'name',
    }));

  return (
    <Table.ScrollContainer minWidth={640}>
      <Table highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <SortableHeader
              field="name"
              label={t('leaderboard_player')}
              title={t('leaderboard_player')}
              sorting={sorting}
              onSort={onSort}
              className={classes.name}
            />
            {COLUMNS.map(({ field, short, full }) => (
              <SortableHeader
                key={field}
                field={field}
                label={t(short)}
                title={t(full)}
                sorting={sorting}
                onSort={onSort}
              />
            ))}
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {sortRows(rows, sorting).map((row) => (
            <Table.Tr key={row.profile_id}>
              <Table.Th scope="row" className={classes.name} title={row.name}>
                {row.name}
              </Table.Th>
              {COLUMNS.map(({ field }) => (
                <Table.Td key={field}>
                  <Text size="sm" fw={field === sorting.field ? 700 : 400}>
                    {row[field] ?? 0}
                  </Text>
                </Table.Td>
              ))}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  );
}

export default function LeaderboardPage() {
  const { t } = useTranslation();
  const [tournamentId, setTournamentId] = useQueryState('torneo', parseAsInteger);
  const leaderboard = getLeaderboard(tournamentId);
  const tournaments = getLeaderboardTournaments();

  useEffect(() => setTitle(t('leaderboard_title')), [t]);

  const rows = leaderboard.data?.data ?? [];
  const options = (tournaments.data?.data ?? []).map((tournament) => ({
    value: `${tournament.id}`,
    label: tournament.name,
  }));

  return (
    <PublicLayout>
      <Container size="lg" py="xl">
        <Stack gap="md">
          <Title order={1}>{t('leaderboard_title')}</Title>
          <Text c="dimmed">{t('leaderboard_description')}</Text>
          <Select
            label={t('leaderboard_filter_label')}
            placeholder={t('leaderboard_all_tournaments')}
            data={options}
            value={tournamentId != null ? `${tournamentId}` : null}
            onChange={(value) => setTournamentId(value != null ? Number(value) : null)}
            clearable
            searchable
            size="md"
            maw={360}
          />

          {leaderboard.error ? (
            <RequestErrorAlert error={leaderboard.error} />
          ) : leaderboard.isLoading ? (
            <TableSkeletonSingleColumn />
          ) : rows.length < 1 ? (
            <EmptyState message={t('leaderboard_empty')} />
          ) : (
            <LeaderboardTable rows={rows} />
          )}
        </Stack>
      </Container>
    </PublicLayout>
  );
}
