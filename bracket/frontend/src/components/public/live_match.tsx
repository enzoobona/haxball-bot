import { Stack } from '@mantine/core';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { TeamCrest } from '@components/shared/team_crest';
import PreloadLink from '@components/utils/link';
import { LiveMatch, TeamSummary } from '@openapi';
import { getLiveMatches } from '@services/fan';

import classes from './live_match.module.css';

function formatClock(seconds: number) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

/** El reloj avanza en el navegador entre una consulta y la siguiente. */
function useClock(match: LiveMatch) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    setElapsed(0);
    if (!match.running) return undefined;
    const start = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 250);
    return () => clearInterval(timer);
  }, [match.clock_seconds, match.running]);

  return match.clock_seconds + elapsed;
}

function Side({ team }: { team: TeamSummary }) {
  return (
    <div className={classes.team}>
      <TeamCrest name={team.name} emoji={team.emoji} logoPath={team.logo_path} size={64} />
      <span>{team.name}</span>
    </div>
  );
}

function LiveCard({ match }: { match: LiveMatch }) {
  const { t } = useTranslation();
  const clock = useClock(match);

  return (
    <PreloadLink
      className={classes.card}
      href={`/tournaments/${match.dashboard_endpoint}/dashboard`}
    >
      <div className={classes.bar}>
        <span className={classes.live}>
          <span className={classes.dot} aria-hidden />
          {t('live_badge')}
        </span>
        <span>{match.tournament_name}</span>
        <span className={classes.clock}>
          {t(`live_phase_${match.phase.toLowerCase()}`)}
          {match.phase === 'HALFTIME' ? '' : ` ${formatClock(clock)}`}
        </span>
      </div>
      <div className={classes.board}>
        <Side team={match.team1} />
        <div
          className={classes.score}
          role="status"
          aria-label={`${match.team1.name} ${match.score1}, ${match.team2.name} ${match.score2}`}
        >
          <span key={`a${match.score1}`} className={classes.goal}>
            {match.score1}
          </span>
          <span aria-hidden>-</span>
          <span key={`b${match.score2}`} className={classes.goal}>
            {match.score2}
          </span>
        </div>
        <Side team={match.team2} />
      </div>
    </PreloadLink>
  );
}

/** Los partidos en juego (de un torneo, o de todos). Sin ninguno no ocupa lugar. */
export default function LiveMatches({ tournamentId }: { tournamentId?: number }) {
  const matches = (getLiveMatches().data?.data ?? []).filter(
    (match) => tournamentId == null || match.tournament_id === tournamentId,
  );
  if (matches.length === 0) return null;

  return (
    <Stack gap="md">
      {matches.map((match) => (
        <LiveCard key={match.match_id} match={match} />
      ))}
    </Stack>
  );
}
