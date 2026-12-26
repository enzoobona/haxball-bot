import { Center, Group, Paper, Table, Text, Tooltip, VisuallyHidden } from '@mantine/core';

import { useTranslation } from 'react-i18next';

import { TeamLink } from '@components/public/entity_links';
import { EmptyTableInfo } from '@components/no_content/empty_table_info';
import { formatStageItemInput } from '@components/utils/stage_item_input';
import { TeamCrest } from '@components/shared/team_crest';

import { StageItemInputFinal, StageItemWithRounds } from '@openapi';

import { ThNotSortable } from './table';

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

  // El orden (puntos, DG, goles a favor, partido entre sí) lo calcula el backend.
  const standings = new Map(stageItem.standings.map((row) => [row.stage_item_input_id, row]));
  const sortedTeams = [...teams_with_inputs].sort(
    (a, b) => (standings.get(a.id)?.position ?? 0) - (standings.get(b.id)?.position ?? 0),
  );

  const rows = sortedTeams.slice(0, maxTeamsToDisplay).map((team_with_input, index) => {
    const played =
      (team_with_input.wins ?? 0) + (team_with_input.draws ?? 0) + (team_with_input.losses ?? 0);

    const teamName = formatStageItemInput(team_with_input, stageItemsLookup);

    const team = team_with_input.team;
    const goals = standings.get(team_with_input.id);
    const difference = goals?.goal_difference ?? 0;
    const qualifies = qualifyingPositions?.has(index + 1) ?? false;

    return (
      <Table.Tr key={team_with_input.id} className={qualifies ? classes.qualifies : undefined}>
        <Table.Td w={{ base: '2.25rem', xs: '4rem' }} px={{ base: 2, xs: 'sm' }}>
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
        <Table.Td style={{ width: '100%', maxWidth: 0 }} px={{ base: 6, xs: 'sm' }}>
          <Group gap={6} wrap="nowrap">
            <TeamCrest name={team.name} logoPath={team.logo_path} emoji={team.emoji} size={24} />

            <Tooltip label={teamName ?? team.name}>
              <Text
                fw={600}
                lineClamp={2}
                lh={1.25}
                style={{ minWidth: 0, overflowWrap: 'anywhere' }}
              >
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

        <Table.Td visibleFrom="md" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{goals?.goals_for ?? 0}</Text>
        </Table.Td>

        <Table.Td visibleFrom="md" style={{ width: '5rem', textAlign: 'center' }}>
          <Text fw={500}>{goals?.goals_against ?? 0}</Text>
        </Table.Td>

        <Table.Td w={{ base: '2.25rem', xs: '4rem' }} ta="center" px={{ base: 2, xs: 'sm' }}>
          <Text fw={500}>{difference > 0 ? `+${difference}` : difference}</Text>
        </Table.Td>

        <Table.Td w={{ base: '2.5rem', xs: '6rem' }} ta="center" px={{ base: 2, xs: 'sm' }}>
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
            <ThNotSortable>{t('name_table_header')}</ThNotSortable>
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
            <ThNotSortable visibleFrom="md">
              <abbr title={t('groups_goals_for')} style={{ textDecoration: 'none' }}>
                GF
              </abbr>
            </ThNotSortable>
            <ThNotSortable visibleFrom="md">
              <abbr title={t('groups_goals_against')} style={{ textDecoration: 'none' }}>
                GC
              </abbr>
            </ThNotSortable>
            <ThNotSortable>
              <abbr title={t('groups_goal_difference')} style={{ textDecoration: 'none' }}>
                DG
              </abbr>
            </ThNotSortable>
            <ThNotSortable>
              <Text component="span" inherit visibleFrom="xs">
                {t('points_table_header')}
              </Text>
              <Text
                component="abbr"
                inherit
                hiddenFrom="xs"
                td="none"
                title={t('points_table_header')}
              >
                Pts
              </Text>
            </ThNotSortable>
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
