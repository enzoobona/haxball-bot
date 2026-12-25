import { Paper, Text } from '@mantine/core';

import { TeamBadge } from '@components/shared/team_badge';
import { DateTime } from '@components/utils/datetime';
import { MatchSummary, TeamSummary } from '@openapi';
import { teamLogoUrl } from '@services/overview';
import { useTranslation } from 'react-i18next';

import { TeamLink } from './entity_links';
import classes from './match_summary.module.css';

function Row({ team, score, lost }: { team?: TeamSummary | null; score?: number; lost: boolean }) {
  const { t } = useTranslation();
  return (
    <div className={classes.row} data-lost={lost || undefined}>
      {team ? (
        <TeamLink teamId={team.id}>
          <TeamBadge name={team.name} emoji={team.emoji} imageUrl={teamLogoUrl(team.logo_path)} />
        </TeamLink>
      ) : (
        <Text c="dimmed">{t('ui_team_to_be_defined')}</Text>
      )}
      {score != null ? <span className={classes.score}>{score}</span> : null}
    </div>
  );
}

export default function MatchSummaryCard({
  match,
  played,
}: {
  match: MatchSummary;
  played: boolean;
}) {
  const s1 = match.score1 ?? 0;
  const s2 = match.score2 ?? 0;
  return (
    <Paper withBorder radius="md" px="md" py="sm">
      <Row team={match.team1} score={played ? s1 : undefined} lost={played && s1 < s2} />
      <Row team={match.team2} score={played ? s2 : undefined} lost={played && s2 < s1} />
      {!played && match.start_time ? (
        <Text size="sm" c="dimmed" mt={4}>
          <DateTime datetime={match.start_time} />
        </Text>
      ) : null}
    </Paper>
  );
}
