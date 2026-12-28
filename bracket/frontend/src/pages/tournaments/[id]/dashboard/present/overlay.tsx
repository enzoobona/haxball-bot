import React, { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useSearchParams } from 'react-router';

import { TeamCrest } from '@components/shared/team_crest';
import { MatchSummary, TeamSummary, Tournament } from '@openapi';
import { getTournamentResponseByEndpointName } from '@services/dashboard';
import { getOverview } from '@services/overview';

import classes from './overlay.module.css';

function TeamRow({ team, score }: { team?: TeamSummary | null; score?: number }) {
  const { t } = useTranslation();
  return (
    <div className={classes.row}>
      {team ? (
        <TeamCrest name={team.name} emoji={team.emoji} logoPath={team.logo_path} size={44} />
      ) : null}
      <span className={classes.name}>{team?.name ?? t('overlay_tbd')}</span>
      {score != null ? <span className={classes.number}>{score}</span> : null}
    </div>
  );
}

function MatchCard({
  title,
  match,
  played,
}: {
  title: string;
  match: MatchSummary;
  played: boolean;
}) {
  return (
    <section className={classes.card}>
      <h2 className={classes.heading}>{title}</h2>
      <TeamRow team={match.team1} score={played ? match.score1 : undefined} />
      <TeamRow team={match.team2} score={played ? match.score2 : undefined} />
    </section>
  );
}

function Overlay({ tournament }: { tournament: Tournament }) {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const overview = getOverview(tournament.id).data?.data;
  // `?ver=proximo,resultado,goleadores` elige qué tarjetas salen; sin nada, las tres.
  const wanted = (params.get('ver') ?? 'proximo,resultado,goleadores').split(',');

  if (overview == null) return null;

  const latest = overview.latest_results?.[0];
  const scorers = (overview.top_scorers ?? []).slice(0, 5);
  const champion = overview.result?.champion;

  return (
    <main className={classes.overlay}>
      {champion ? (
        <section className={classes.card}>
          <h2 className={classes.heading}>{t('ui_champion')}</h2>
          <TeamRow team={champion} />
        </section>
      ) : null}
      {wanted.includes('proximo') && !champion && overview.next_match ? (
        <MatchCard title={t('ui_next_match')} match={overview.next_match} played={false} />
      ) : null}
      {wanted.includes('resultado') && latest ? (
        <MatchCard title={t('overlay_last_result')} match={latest} played />
      ) : null}
      {wanted.includes('goleadores') && scorers.length > 0 ? (
        <section className={classes.card}>
          <h2 className={classes.heading}>{t('ui_scorers')}</h2>
          {scorers.map((scorer) => (
            <div key={scorer.player_id} className={classes.row}>
              <span className={classes.name}>{scorer.name}</span>
              <span className={classes.number}>{scorer.goals}</span>
            </div>
          ))}
        </section>
      ) : null}
    </main>
  );
}

export default function OverlayPage() {
  // Solo mientras esta pantalla está abierta: el resto del sitio conserva su fondo.
  useEffect(() => {
    document.documentElement.dataset.overlay = '';
    return () => {
      delete document.documentElement.dataset.overlay;
    };
  }, []);

  const tournamentDataFull = getTournamentResponseByEndpointName();
  // Mientras carga no se muestra nada: en el stream no puede aparecer un esqueleto.
  if (React.isValidElement(tournamentDataFull)) return null;

  return <Overlay tournament={tournamentDataFull as Tournament} />;
}
