import { Button, Group, Paper, Stack, Text, Title } from '@mantine/core';
import { IconTrophy } from '@tabler/icons-react';
import React from 'react';
import { useTranslation } from 'react-i18next';

import { DashboardShell, getTournamentHeadTitle } from '@components/dashboard/layout';
import { replayChampion } from '@components/public/champion_celebration';
import { PlayerLink } from '@components/public/entity_links';
import LiveMatches from '@components/public/live_match';
import MatchSummaryCard from '@components/public/match_summary';
import MvpVoting from '@components/public/mvp_voting';
import ShareChampionButton from '@components/public/share_champion_button';
import { EmptyState, Section } from '@components/shared/section';
import { TeamBadge } from '@components/shared/team_badge';
import RequestErrorAlert from '@components/utils/error_alert';
import PreloadLink from '@components/utils/link';
import { TableSkeletonTwoColumns } from '@components/utils/skeletons';
import { setTitle } from '@components/utils/util';
import { Tournament, TournamentResult } from '@openapi';
import { getTournamentResponseByEndpointName } from '@services/dashboard';
import { getOverview } from '@services/overview';
import { TeamCrest } from '@components/shared/team_crest';
import classes from './overview.module.css';

function Champion({
  result,
  tournamentName,
}: {
  result: TournamentResult;
  tournamentName: string;
}) {
  const { t } = useTranslation();
  const { champion, runner_up: runnerUp, top_scorer: topScorer } = result;
  if (champion == null) return null;

  return (
    <Paper withBorder radius="lg" p="lg" className={classes.champion}>
      <Group gap="md" wrap="nowrap">
        <IconTrophy size={40} stroke={1.6} aria-hidden />
        <TeamCrest
          name={champion.name}
          emoji={champion.emoji}
          logoPath={champion.logo_path}
          size={64}
        />
        <div style={{ minWidth: 0 }}>
          <Text c="dimmed">{t('ui_champion')}</Text>
          <Title order={2} style={{ overflowWrap: 'anywhere' }}>
            {champion.name}
          </Title>
        </div>
      </Group>
      {runnerUp ? (
        <Group gap="xs" mt="md" wrap="nowrap">
          <Text c="dimmed">{t('ui_runner_up')}</Text>
          <TeamBadge
            name={runnerUp.name}
            emoji={runnerUp.emoji}
            logoPath={runnerUp.logo_path}
            size="sm"
          />
        </Group>
      ) : null}
      {topScorer ? (
        <Text mt="xs">{t('ui_top_scorer', { name: topScorer.name, count: topScorer.goals })}</Text>
      ) : null}
      <Group mt="md" gap="sm">
        <Button variant="default" onClick={replayChampion}>
          {t('champion_replay')}
        </Button>
        <ShareChampionButton result={result} tournamentName={tournamentName} />
      </Group>
    </Paper>
  );
}

function Overview({ tournament }: { tournament: Tournament }) {
  const { t } = useTranslation();
  const swr = getOverview(tournament.id);
  const base = `/tournaments/${tournament.dashboard_endpoint}/dashboard`;
  const overview = swr.data?.data;

  if (overview == null) {
    return swr.error ? <RequestErrorAlert error={swr.error} /> : <TableSkeletonTwoColumns />;
  }

  const results = overview.latest_results ?? [];
  const scorers = overview.top_scorers ?? [];

  return (
    <Stack gap="xl">
      <LiveMatches tournamentId={tournament.id} />
      {overview.result ? (
        <Champion result={overview.result} tournamentName={tournament.name} />
      ) : null}
      <MvpVoting tournamentId={tournament.id} />

      {overview.next_match ? (
        <Section title={t('ui_next_match')}>
          <MatchSummaryCard match={overview.next_match} played={false} />
        </Section>
      ) : null}

      <Section title={t('ui_latest_results')}>
        {results.length < 1 ? (
          <EmptyState message={t('ui_no_results_yet')} />
        ) : (
          results.map((match) => <MatchSummaryCard key={match.match_id} match={match} played />)
        )}
        <Button component={PreloadLink} href={`${base}/matches`} variant="default" w="fit-content">
          {t('ui_all_matches')}
        </Button>
      </Section>

      <Section title={t('ui_scorers')}>
        {scorers.length < 1 ? (
          <EmptyState message={t('ui_no_goals_yet')} />
        ) : (
          <ol className={classes.scorers}>
            {scorers.map((scorer) => (
              <li key={scorer.player_id}>
                <span className={classes.name}>
                  <PlayerLink playerId={scorer.player_id}>{scorer.name}</PlayerLink>
                </span>
                <span className={classes.goals}>
                  {t('ui_goals_count', { count: scorer.goals })}
                </span>
              </li>
            ))}
          </ol>
        )}
      </Section>
    </Stack>
  );
}

export default function DashboardOverviewPage() {
  const tournamentDataFull = getTournamentResponseByEndpointName();
  if (React.isValidElement(tournamentDataFull)) return tournamentDataFull;
  const tournament = tournamentDataFull as Tournament;

  setTitle(getTournamentHeadTitle(tournament));

  return (
    <DashboardShell tournamentData={tournament}>
      <Overview tournament={tournament} />
    </DashboardShell>
  );
}
