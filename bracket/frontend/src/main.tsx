import { Center, Loader, MantineProvider } from '@mantine/core';
import '@mantine/core/styles.css';
import '@mantine/dates/styles.css';
import '@mantine/dropzone/styles.css';
import { Notifications } from '@mantine/notifications';
import '@mantine/notifications/styles.css';
import '@mantine/spotlight/styles.css';
import { NuqsAdapter } from 'nuqs/adapters/react-router/v7';
import { ReactNode, StrictMode, Suspense, lazy } from 'react';
import { createRoot } from 'react-dom/client';
import { I18nextProvider } from 'react-i18next';
import { BrowserRouter, Route, Routes as RouterRoutes } from 'react-router';

import i18n from '../i18n';
const BracketSpotlight = lazy(() =>
  import('./components/modals/spotlight').then((m) => ({ default: m.BracketSpotlight })),
);
import HomePage from './pages';
import LeaderboardPage from './pages/leaderboard';
import NotFoundPage from './pages/404';
const ClubsPage = lazy(() => import('./pages/clubs'));
const GeneralTeamsPage = lazy(() => import('./pages/equipos'));
const CreateAccountPage = lazy(() => import('./pages/create_account'));
const CreateDemoAccountPage = lazy(() => import('./pages/demo'));
const LoginPage = lazy(() => import('./pages/login'));
const PlayerPage = lazy(() => import('./pages/player'));
const PasswordResetPage = lazy(() => import('./pages/password_reset'));
import DashboardOverviewPage from './pages/tournaments/[id]/dashboard';
import DashboardMatchesPage from './pages/tournaments/[id]/dashboard/matches';
import DashboardNotFoundPage from './pages/tournaments/[id]/dashboard/dashboard_404';
const CourtsPresentPage = lazy(() => import('./pages/tournaments/[id]/dashboard/present/courts'));
const StandingsPresentPage = lazy(
  () => import('./pages/tournaments/[id]/dashboard/present/standings'),
);
import DashboardStandingsPage from './pages/tournaments/[id]/dashboard/standings';
import DashboardBracketPage from './pages/tournaments/[id]/dashboard/bracket';
import DashboardPlayerPage from './pages/tournaments/[id]/dashboard/player';
import DashboardStatsPage from './pages/tournaments/[id]/dashboard/stats';
import DashboardTeamPage from './pages/tournaments/[id]/dashboard/team';
import DashboardTeamsPage from './pages/tournaments/[id]/dashboard/teams';
import PublicHomePage from './pages/public_home';
import PremieresPage from './pages/premieres';
import DashboardProdePage from './pages/tournaments/[id]/dashboard/prode';
import OverlayPage from './pages/tournaments/[id]/dashboard/present/overlay';
import { isAdminSession } from '@services/local_storage';
import { theme } from './theme';
const PlayersPage = lazy(() => import('./pages/tournaments/[id]/players'));
const RankingsPage = lazy(() => import('./pages/tournaments/[id]/rankings'));
const ResultsPage = lazy(() => import('./pages/tournaments/[id]/results'));
const SchedulePage = lazy(() => import('./pages/tournaments/[id]/schedule'));
const SettingsPage = lazy(() => import('./pages/tournaments/[id]/settings'));
const StagesPage = lazy(() => import('./pages/tournaments/[id]/stages'));
const SwissTournamentPage = lazy(
  () => import('./pages/tournaments/[id]/stages/swiss/[stage_item_id]'),
);
const TeamsPage = lazy(() => import('./pages/tournaments/[id]/teams'));
const UserPage = lazy(() => import('./pages/user'));

const PlayersStatsPage = lazy(() => import('./pages/tournaments/[id]/players_stats'));
const StandingsPage = lazy(() => import('./pages/tournaments/[id]/standings'));

// Las pantallas diferidas muestran un cargador mientras bajan. Se envuelve `Routes` para no
// cambiar la sangría de la lista de rutas.
function Routes({ children }: { children: ReactNode }) {
  return (
    <Suspense
      fallback={
        <Center mih="60vh">
          <Loader />
        </Center>
      }
    >
      <RouterRoutes>{children}</RouterRoutes>
    </Suspense>
  );
}

function AnalyticsScript() {
  if (import.meta.env.VITE_ANALYTICS_SCRIPT_SRC == null) {
    return null;
  }

  var script = document.createElement('script');
  script.setAttribute('async', '');
  script.setAttribute('data-domain', import.meta.env.VITE_ANALYTICS_DATA_DOMAIN);
  script.setAttribute('data-website-id', import.meta.env.VITE_ANALYTICS_DATA_WEBSITE_ID);
  script.setAttribute('src', import.meta.env.VITE_ANALYTICS_SCRIPT_SRC);
  document.head.appendChild(script);
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <NuqsAdapter>
      <BrowserRouter>
        <I18nextProvider i18n={i18n}>
          <MantineProvider defaultColorScheme="dark" theme={theme}>
            {isAdminSession() ? (
              <Suspense fallback={null}>
                <BracketSpotlight />
              </Suspense>
            ) : null}
            <Notifications />
            <Routes>
              <Route index element={<HomePage />} />
              <Route path="/torneos" element={<PublicHomePage />} />
              <Route path="/estrenos" element={<PremieresPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/clubs" element={<ClubsPage />} />
              <Route path="/equipos" element={<GeneralTeamsPage />} />
              <Route path="/demo" element={<CreateDemoAccountPage />} />
              <Route path="/user" element={<UserPage />} />
              <Route path="/jugador" element={<PlayerPage />} />
              <Route path="/leaderboard" element={<LeaderboardPage />} />
              <Route path="/password-reset" element={<PasswordResetPage />} />
              <Route path="/create-account" element={<CreateAccountPage />} />

              <Route path="/tournaments">
                <Route path=":id">
                  <Route path="players" element={<PlayersPage />} />
                  <Route path="players_stats" element={<PlayersStatsPage />} />
                  <Route path="standings" element={<StandingsPage />} />
                  <Route path="teams" element={<TeamsPage />} />
                  <Route path="schedule" element={<SchedulePage />} />
                  <Route path="rankings" element={<RankingsPage />} />
                  <Route path="settings" element={<SettingsPage />} />
                  <Route path="results" element={<ResultsPage />} />
                  <Route path="stages">
                    <Route index element={<StagesPage />} />
                    <Route path="swiss/:stage_item_id" element={<SwissTournamentPage />} />
                  </Route>
                  <Route path="dashboard">
                    <Route index element={<DashboardOverviewPage />} />
                    <Route path="matches" element={<DashboardMatchesPage />} />
                    <Route path="bracket" element={<DashboardBracketPage />} />
                    <Route path="prode" element={<DashboardProdePage />} />
                    <Route path="standings" element={<DashboardStandingsPage />} />
                    <Route path="stats">
                      <Route index element={<DashboardStatsPage />} />
                      <Route path="players/:player_id" element={<DashboardPlayerPage />} />
                    </Route>
                    <Route path="teams">
                      <Route index element={<DashboardTeamsPage />} />
                      <Route path=":team_id" element={<DashboardTeamPage />} />
                    </Route>
                    <Route path="present">
                      <Route path="courts" element={<CourtsPresentPage />} />
                      <Route path="standings" element={<StandingsPresentPage />} />
                      <Route path="overlay" element={<OverlayPage />} />
                    </Route>
                    <Route path="*" element={<DashboardNotFoundPage />} />
                  </Route>
                </Route>
              </Route>
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </MantineProvider>
        </I18nextProvider>
      </BrowserRouter>
    </NuqsAdapter>
  </StrictMode>,
);

AnalyticsScript();
