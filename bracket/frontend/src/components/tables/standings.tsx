import { Avatar, Center, Group, Paper, Table, Text, Tooltip, VisuallyHidden } from '@mantine/core';

import { useTranslation } from 'react-i18next';

import { TeamLink } from '@components/public/entity_links';
import { EmptyTableInfo } from '@components/no_content/empty_table_info';
import { formatStageItemInput } from '@components/utils/stage_item_input';
import { getBaseApiUrl } from '@services/adapter';

import { StageItemInputFinal, StageItemWithRounds } from '@openapi';

import { ThNotSortable, ThSortable, getTableState, sortTableEntries } from './table';

import TableLayoutLarge from './table_large';
import classes from './standings.module.css';

export function StandingsTableForStageItem({
  teams_with_inputs,
  stageItem,
  stageItemsLookup,
  maxTeamsToDisplay,
  qualifyingPositions,
}: {
  teams_with_inputs: StageItemInputFinal[];
  stageItem: StageItemWithRounds;
  fontSizeInPixels?: number;
  stageItemsLookup: any;
  maxTeamsToDisplay: number;
  qualifyingPositions?: Set<number>;
}) {
  const { t } = useTranslation();

  const tableState = getTableState('points', false);

  const sortedTeams = [...teams_with_inputs].sort((p1, p2) => {
    const pointsComparison = Number(p2.points ?? 0) - Number(p1.points ?? 0);

    if (pointsComparison !== 0) {
      return pointsComparison;
    }

    const winsComparison = (p2.wins ?? 0) - (p1.wins ?? 0);

    if (winsComparison !== 0) {
      return winsComparison;
    }

    const drawsComparison = (p2.draws ?? 0) - (p1.draws ?? 0);

    if (drawsComparison !== 0) {
      return drawsComparison;
    }

    return sortTableEntries(p1, p2, tableState);
  });

  const rows = sortedTeams.slice(0, maxTeamsToDisplay).map((team_with_input, index) => {
    const played =
      (team_with_input.wins ?? 0) + (team_with_input.draws ?? 0) + (team_with_input.losses ?? 0);

    const teamName = formatStageItemInput(team_with_input, stageItemsLookup);

    const team = team_with_input.team;
    const qualifies = qualifyingPositions?.has(index + 1) ?? false;

    return (
      <Table.Tr key={team_with_input.id} className={qualifies ? classes.qualifies : undefined}>
        <Table.Td w={{ base: '2.75rem', xs: '4rem' }} px={{ base: 4, xs: 'sm' }}>
          <Center>
            <div
              className={classes.position}
              data-position={index + 1 <= 3 ? index + 1 : undefined}
            >
              {index + 1}
            </div>
            {qualifies ? <VisuallyHidden>{t('ui_qualifies')}</VisuallyHidden> : null}
          </Center>
        </Table.Td>

        {/* width 100% + maxWidth 0: la columna del nombre se achica (con "…") y deja ver los puntos. */}
        <Table.Td style={{ width: '100%', maxWidth: 0 }}>
          <Group gap={8} wrap="nowrap">
            <Avatar
              src={team.logo_path ? `${getBaseApiUrl()}/static/team-logos/${team.logo_path}` : null}
              alt={team.name}
              radius="xl"
              size="2.25rem"
              visibleFrom="xs"
            >
              {team.name.slice(0, 2).toUpperCase()}
            </Avatar>

            <Tooltip label={teamName ?? team.name}>
              <Text fw={600} truncate="end" style={{ minWidth: 0 }}>
                <TeamLink teamId={team.id}>{teamName ?? team.name}</TeamLink>
              </Text>
            </Tooltip>
          </Group>
        </Table.Td>

        <Table.Td visibleFrom="xs" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{played}</Text>
        </Table.Td>

        <Table.Td visibleFrom="sm" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{team_with_input.wins ?? 0}</Text>
        </Table.Td>

        <Table.Td visibleFrom="sm" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{team_with_input.draws ?? 0}</Text>
        </Table.Td>

        <Table.Td visibleFrom="sm" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{team_with_input.losses ?? 0}</Text>
        </Table.Td>

        <Table.Td w={{ base: '3.5rem', xs: '6rem' }} ta="center">
          <Text fw={800} size="lg">
            {team_with_input.points ?? 0}
          </Text>
        </Table.Td>
      </Table.Tr>
    );
  });

  if (rows.length < 1) {
    return <EmptyTableInfo entity_name={t('teams_title')} />;
  }

  return (
    <Paper withBorder radius="lg" shadow="xs" style={{ overflow: 'hidden' }}>
      {' '}
      <TableLayoutLarge display_mode="presentation">
        <Table.Thead>
          <Table.Tr>
            {' '}
            <ThNotSortable>#</ThNotSortable>
            <ThSortable state={tableState} field="name">
              {t('name_table_header')}
            </ThSortable>
            <ThNotSortable visibleFrom="xs">
              <abbr title={t('table_played')} style={{ textDecoration: 'none' }}>
                PJ
              </abbr>
            </ThNotSortable>
            <ThNotSortable visibleFrom="sm">
              <abbr title={t('table_won')} style={{ textDecoration: 'none' }}>
                V
              </abbr>
            </ThNotSortable>
            <ThNotSortable visibleFrom="sm">
              <abbr title={t('table_drawn')} style={{ textDecoration: 'none' }}>
                E
              </abbr>
            </ThNotSortable>
            <ThNotSortable visibleFrom="sm">
              <abbr title={t('table_lost')} style={{ textDecoration: 'none' }}>
                D
              </abbr>
            </ThNotSortable>
            <ThSortable state={tableState} field="points">
              {t('points_table_header')}
            </ThSortable>
          </Table.Tr>
        </Table.Thead>

        <Table.Tbody>{rows}</Table.Tbody>
      </TableLayoutLarge>
      {qualifyingPositions?.size ? (
        <Text size="sm" c="dimmed" p="sm" className={classes.legend}>
          {t('ui_qualifying_legend')}
        </Text>
      ) : null}
    </Paper>
  );
}
