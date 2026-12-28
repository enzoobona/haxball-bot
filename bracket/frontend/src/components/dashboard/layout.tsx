import {
  Anchor,
  Badge,
  Center,
  Container,
  Group,
  Image,
  Skeleton,
  Text,
  Title,
} from '@mantine/core';
import {
  IconArrowLeft,
  IconBrackets,
  IconCalendar,
  IconChartBar,
  IconHome,
  IconListNumbers,
  IconTarget,
  IconUsers,
} from '@tabler/icons-react';
import i18n from 'i18next';
import { ReactNode, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import QRCode from 'react-qr-code';
import { useLocation } from 'react-router';

import ChampionCelebration from '@components/public/champion_celebration';
import PublicLayout from '@components/public/public_layout';
import PreloadLink from '@components/utils/link';
import { getBaseURL } from '@components/utils/util';
import { Tournament } from '@openapi';
import { getBaseApiUrl, getStagesLive } from '@services/adapter';
import { TournamentPhase, getPhase } from './phase';
import { SITE_NAME } from '../../config';
import classes from './layout.module.css';

export function TournamentQRCode({ tournamentDataFull }: { tournamentDataFull: Tournament }) {
  if (tournamentDataFull == null) {
    return null;
  }
  return (
    <div
      style={{
        width: '100%',
        background: 'white',
        marginTop: '2rem',
        maxWidth: '400px',
        height: 'auto',
        borderRadius: '16px',
        alignSelf: 'end',
      }}
    >
      <Center>
        <QRCode
          style={{ margin: '24px' }}
          // @ts-ignore
          size="auto"
          value={`${getBaseURL()}/tournaments/${tournamentDataFull.dashboard_endpoint}/dashboard`}
        />
      </Center>
    </div>
  );
}

export function TournamentLogo({ tournamentDataFull }: { tournamentDataFull: Tournament }) {
  if (tournamentDataFull == null) {
    return <Skeleton height={150} radius="xl" mb="xl" />;
  }
  return tournamentDataFull.logo_path ? (
    <>
      <Image
        radius="lg"
        mt="1rem"
        alt={i18n.t('logo_alt_tournament')}
        src={`${getBaseApiUrl()}/static/tournament-logos/${tournamentDataFull.logo_path}`}
        style={{ maxWidth: '400px' }}
      />
    </>
  ) : null;
}

export function getTournamentHeadTitle(tournamentDataFull: Tournament) {
  return tournamentDataFull !== null ? `${tournamentDataFull.name} | ${SITE_NAME}` : SITE_NAME;
}

export function TournamentTitle({ tournamentDataFull }: { tournamentDataFull: Tournament }) {
  return tournamentDataFull != null ? (
    <Title>{tournamentDataFull.name}</Title>
  ) : (
    <Skeleton height={50} radius="lg" mb="xl" />
  );
}

// Primero lo que un viewer viene a buscar en cada momento del torneo.
function getTabOrder(phase: TournamentPhase) {
  const order = {
    upcoming: ['overview', 'teams', 'matches', 'prode', 'bracket', 'standings', 'stats'],
    groups: ['overview', 'matches', 'prode', 'standings', 'stats', 'bracket', 'teams'],
    cup: ['overview', 'bracket', 'matches', 'prode', 'stats', 'standings', 'teams'],
    finished: ['overview', 'bracket', 'standings', 'stats', 'prode', 'teams', 'matches'],
  } as const;
  return order[phase];
}

// Las páginas de jugador/equipo (`.../stats/players/1`, `.../teams/3`) mantienen activa su pestaña.
function isTabActive(link: string, pathName: string, base: string) {
  return link === pathName || (link !== base && pathName.startsWith(`${link}/`));
}

export function DoubleHeader({ tournamentData }: { tournamentData: Tournament }) {
  const { t } = useTranslation();
  const location = useLocation();
  const endpoint = tournamentData.dashboard_endpoint || '';
  const base = `/tournaments/${endpoint}/dashboard`;
  const pathName = location.pathname.replace('[id]', endpoint).replace(/\/+$/, '');
  const finished = tournamentData.status === 'ARCHIVED';
  const upcoming = !finished && new Date(tournamentData.start_time).getTime() > Date.now();
  const tabsRef = useRef<HTMLElement>(null);
  const stages = getStagesLive(tournamentData.id).data?.data;

  // En el celular no entran todas las pestañas: la activa se trae a la vista.
  useEffect(() => {
    const nav = tabsRef.current;
    const active = nav?.querySelector<HTMLElement>('[data-active]');
    if (nav && active) {
      nav.scrollLeft =
        active.offsetLeft - nav.offsetLeft - (nav.clientWidth - active.clientWidth) / 2;
    }
  }, [pathName, stages != null]);

  const allTabs = {
    overview: { link: base, label: t('ui_tab_overview'), icon: IconHome },
    matches: { link: `${base}/matches`, label: t('matches_title'), icon: IconCalendar },
    bracket: { link: `${base}/bracket`, label: t('bracket_title'), icon: IconBrackets },
    standings: { link: `${base}/standings`, label: t('standings_title'), icon: IconListNumbers },
    stats: { link: `${base}/stats`, label: t('stats_title'), icon: IconChartBar },
    teams: { link: `${base}/teams`, label: t('public_teams_title'), icon: IconUsers },
    prode: { link: `${base}/prode`, label: t('prode_tab'), icon: IconTarget },
  };
  // Sin grupos ni suizo no hay tabla que mostrar.
  const onlyElimination =
    stages != null &&
    stages.some((stage) => stage.stage_items.length > 0) &&
    stages.every((stage) => stage.stage_items.every((i) => i.type === 'SINGLE_ELIMINATION'));
  const tabs = getTabOrder(getPhase(tournamentData, stages))
    .filter((key) => key !== 'standings' || !onlyElimination)
    .map((key) => allTabs[key]);

  return (
    <header className={'ui-pitch'}>
      <Container size="lg" pt="md">
        <Anchor component={PreloadLink} href="/" size="sm" c="dimmed" className={classes.back}>
          <IconArrowLeft size={14} />
          {t('public_back_to_tournaments')}
        </Anchor>

        <Group wrap="nowrap" gap="md" mt="sm" align="center">
          {tournamentData.logo_path ? (
            <img
              className={classes.logo}
              src={`${getBaseApiUrl()}/static/tournament-logos/${tournamentData.logo_path}`}
              alt=""
              width={72}
              height={72}
            />
          ) : null}
          <div style={{ minWidth: 0 }}>
            <Title order={1} className={classes.title}>
              {tournamentData.name}
            </Title>
            <Group gap="xs" mt={6}>
              <Badge color={finished ? 'dark' : 'cream.3'} c={finished ? 'white' : 'dark.8'}>
                {finished
                  ? t('public_archived_badge')
                  : upcoming
                    ? t('ui_upcoming_badge')
                    : t('public_open_badge')}
              </Badge>
              {finished ? null : (
                <Text size="xs" c="dimmed">
                  {t('public_updates_automatically')}
                </Text>
              )}
            </Group>
          </div>
        </Group>
      </Container>

      <Container size="lg">
        <nav ref={tabsRef} className={classes.tabs} aria-label={tournamentData.name}>
          {tabs.map((tab) => (
            <PreloadLink
              href={tab.link}
              key={tab.link}
              className={classes.tab}
              data-active={isTabActive(tab.link, pathName, base) || undefined}
            >
              <tab.icon size={18} stroke={1.8} />
              <span>{tab.label}</span>
            </PreloadLink>
          ))}
        </nav>
      </Container>
    </header>
  );
}

// Estructura común de todas las pantallas públicas de un torneo.
export function DashboardShell({
  tournamentData,
  children,
  size = 'md',
}: {
  tournamentData: Tournament;
  children: ReactNode;
  size?: 'sm' | 'md' | 'lg';
}) {
  return (
    <PublicLayout>
      <DoubleHeader tournamentData={tournamentData} />
      <ChampionCelebration tournamentId={tournamentData.id} tournamentName={tournamentData.name} />
      <Container size={size} py="lg">
        {children}
      </Container>
    </PublicLayout>
  );
}
