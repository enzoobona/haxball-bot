import { MantineProvider } from '@mantine/core';
import '@mantine/core/styles.css';
import '@mantine/dates/styles.css';
import '@mantine/dropzone/styles.css';
import { Notifications } from '@mantine/notifications';
import '@mantine/notifications/styles.css';
import '@mantine/spotlight/styles.css';
import { NuqsAdapter } from 'nuqs/adapters/react-router/v7';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { I18nextProvider } from 'react-i18next';
import { BrowserRouter, Route, Routes } from 'react-router';

import i18n from '../i18n';
import { BracketSpotlight } from './components/modals/spotlight';
import HomePage from './pages';
import LeaderboardPage from './pages/leaderboard';
import NotFoundPage from './pages/404';
import ClubsPage from './pages/clubs';
import CreateAccountPage from './pages/create_account';
import CreateDemoAccountPage from './pages/demo';
import LoginPage from './pages/login';
import PlayerPage from './pages/player';
import PasswordResetPage from './pages/password_reset';
import DashboardSchedulePage from './pages/tournaments/[id]/dashboard';
import DashboardNotFoundPage from './pages/tournaments/[id]/dashboard/dashboard_404';
import CourtsPresentPage from './pages/tournaments/[id]/dashboard/present/courts';
import StandingsPresentPage from './pages/tournaments/[id]/dashboard/present/standings';
import DashboardStandingsPage from './pages/tournaments/[id]/dashboard/standings';
import DashboardBracketPage from './pages/tournaments/[id]/dashboard/bracket';
import DashboardPlayerPage from './pages/tournaments/[id]/dashboard/player';
import DashboardStatsPage from './pages/tournaments/[id]/dashboard/stats';
import DashboardTeamPage from './pages/tournaments/[id]/dashboard/team';
import DashboardTeamsPage from './pages/tournaments/[id]/dashboard/teams';
import PublicHomePage from './pages/public_home';
import { isAdminSession } from '@services/local_storage';
import { theme } from './theme';
import PlayersPage from './pages/tournaments/[id]/players';
import RankingsPage from './pages/tournaments/[id]/rankings';
import ResultsPage from './pages/tournaments/[id]/results';
import SchedulePage from './pages/tournaments/[id]/schedule';
import SettingsPage from './pages/tournaments/[id]/settings';
import StagesPage from './pages/tournaments/[id]/stages';
import SwissTournamentPage from './pages/tournaments/[id]/stages/swiss/[stage_item_id]';
import TeamsPage from './pages/tournaments/[id]/teams';
import UserPage from './pages/user';

import PlayersStatsPage from './pages/tournaments/[id]/players_stats';
import StandingsPage from './pages/tournaments/[id]/standings';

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
            {isAdminSession() ? <BracketSpotlight /> : null}
            <Notifications />
            <Routes>
              <Route index element={<HomePage />} />
              <Route path="/torneos" element={<PublicHomePage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/clubs" element={<ClubsPage />} />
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
                    <Route index element={<DashboardSchedulePage />} />
                    <Route path="bracket" element={<DashboardBracketPage />} />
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
