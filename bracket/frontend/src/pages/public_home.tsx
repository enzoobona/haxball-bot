import {
  Alert,
  BackgroundImage,
  Badge,
  Box,
  Button,
  Card,
  Container,
  Flex,
  Group,
  Image,
  SimpleGrid,
  Skeleton,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import {
  IconBrandDiscord,
  IconBrandKick,
  IconBroadcast,
  IconCalendar,
  IconTrophy,
} from '@tabler/icons-react';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';

import { NoContent } from '@components/no_content/empty_table_info';
import Countdown from '@components/public/countdown';
import LiveMatches from '@components/public/live_match';
import { EmptyState, Section } from '@components/shared/section';
import PublicLayout from '@components/public/public_layout';
import { DateTime } from '@components/utils/datetime';
import PreloadLink from '@components/utils/link';
import { setTitle } from '@components/utils/util';
import { LeaderboardRow, Premiere, Tournament } from '@openapi';
import { getBaseApiUrl, getPublicTournaments } from '@services/adapter';
import { getHome } from '@services/overview';
import { DISCORD_URL, SITE_NAME, SITE_TAGLINE, STREAM_URL } from '../config';
import classes from './public_home.module.css';

function TournamentCard({ tournament }: { tournament: Tournament }) {
  const { t } = useTranslation();
  const finished = tournament.status === 'ARCHIVED';
  const upcoming = !finished && new Date(tournament.start_time).getTime() > Date.now();
  const href = `/tournaments/${tournament.dashboard_endpoint}/dashboard`;

  return (
    <Card padding={0} radius="lg" withBorder className={classes.card}>
      <Card.Section component={PreloadLink} href={href} className={classes.cover}>
        {tournament.logo_path ? (
          <Image
            h={170}
            fit="cover"
            alt={t('logo_alt_tournament')}
            src={`${getBaseApiUrl()}/static/tournament-logos/${tournament.logo_path}`}
          />
        ) : (
          <Box className={classes.coverFallback}>
            <IconTrophy size={64} stroke={1.3} />
          </Box>
        )}
      </Card.Section>

      <Stack gap="sm" p="lg" style={{ flex: 1 }}>
        <Group justify="space-between" wrap="nowrap" align="flex-start">
          <Title order={3} lineClamp={2}>
            {tournament.name}
          </Title>
          <Badge color={finished ? 'gray' : 'brand'} variant={finished ? 'light' : 'filled'}>
            {finished
              ? t('public_archived_badge')
              : upcoming
                ? t('ui_upcoming_badge')
                : t('public_open_badge')}
          </Badge>
        </Group>

        <Group gap={6} c="dimmed" wrap="nowrap">
          <IconCalendar size={16} />
          <Text size="sm">
            {t('public_starts_on')} <DateTime datetime={tournament.start_time} />
          </Text>
        </Group>

        <Button component={PreloadLink} href={href} fullWidth mt="auto">
          {t('public_hero_cta_watch')}
        </Button>
      </Stack>
    </Card>
  );
}

function TournamentList() {
  const { t } = useTranslation();
  const swr = getPublicTournaments();

  if (swr.isLoading) {
    return (
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
        <Skeleton height={320} radius="lg" />
        <Skeleton height={320} radius="lg" visibleFrom="sm" />
        <Skeleton height={320} radius="lg" visibleFrom="lg" />
      </SimpleGrid>
    );
  }
  if (swr.error) {
    return (
      <Alert color="red" radius="lg" title={t('error_title')}>
        {t('internal_server_error')}
      </Alert>
    );
  }

  const tournaments: Tournament[] = swr.data?.data ?? [];
  if (tournaments.length < 1) {
    return (
      <NoContent
        title={t('public_no_tournaments_title')}
        description={t('public_no_tournaments_description')}
        icon={<IconTrophy size={96} stroke={1.2} />}
      />
    );
  }

  return (
    <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
      {tournaments.map((tournament) => (
        <TournamentCard key={tournament.id} tournament={tournament} />
      ))}
    </SimpleGrid>
  );
}

function dashboardHref(premiere: Premiere) {
  return `/tournaments/${premiere.dashboard_endpoint}/dashboard`;
}

function ExternalLinks() {
  const { t } = useTranslation();
  return (
    <>
      {STREAM_URL ? (
        <Button
          component="a"
          variant="default"
          href={STREAM_URL}
          target="_blank"
          rel="noreferrer"
          size="md"
          leftSection={<IconBrandKick size={20} />}
        >
          {t('public_watch_stream')}
        </Button>
      ) : null}
      {DISCORD_URL ? (
        <Button
          component="a"
          variant="default"
          href={DISCORD_URL}
          target="_blank"
          rel="noreferrer"
          size="md"
          leftSection={<IconBrandDiscord size={20} />}
        >
          {t('public_join_discord')}
        </Button>
      ) : null}
    </>
  );
}

function Hero({ current }: { current?: Premiere | null }) {
  const { t } = useTranslation();
  return (
    <section className={'ui-pitch'}>
      <Container size="lg" py={{ base: 'xl', sm: 56 }}>
        <Flex
          direction={{ base: 'column-reverse', sm: 'row' }}
          align="center"
          justify="space-between"
          gap="lg"
        >
          <Box style={{ flex: 1, minWidth: 0 }} w="100%">
            <Title className={classes.heroTitle}>{current ? current.name : SITE_NAME}</Title>
            <Text className={classes.heroText} mt="sm" maw={560}>
              {current ? t('ui_current_tournament_text') : SITE_TAGLINE}
            </Text>
            <Group mt="lg" gap="sm">
              {current ? (
                <Button component={PreloadLink} href={dashboardHref(current)} size="lg">
                  {t('public_hero_cta_watch')}
                </Button>
              ) : null}
              <ExternalLinks />
            </Group>
          </Box>
          <Image
            src="/logo.webp"
            alt=""
            w={{ base: 176, sm: 280 }}
            h={{ base: 176, sm: 280 }}
            fit="contain"
          />
        </Flex>
      </Container>
    </section>
  );
}

function NextPremiere({ premiere }: { premiere: Premiere }) {
  const { t } = useTranslation();
  return (
    <Card withBorder radius="lg" p={{ base: 'md', sm: 'xl' }}>
      <Stack gap="md" align="flex-start">
        <Text c="dimmed">{t('ui_next_premiere')}</Text>
        <Title order={2} mt={-12}>
          {premiere.name}
        </Title>
        <Countdown until={premiere.start_time} />
        <Text size="sm">
          {t('public_starts_on')} <DateTime datetime={premiere.start_time} />
        </Text>
        {premiere.announcement ? (
          <Text maw={620} style={{ whiteSpace: 'pre-line' }}>
            {premiere.announcement}
          </Text>
        ) : null}
        {premiere.signup_open ? (
          <Text fw={700}>
            {premiere.signup_capacity
              ? t('ui_signup_open_capacity', {
                  confirmed: premiere.confirmed_count,
                  capacity: premiere.signup_capacity,
                })
              : t('ui_signup_open')}
          </Text>
        ) : null}
        <Group gap="sm">
          <Button component={PreloadLink} href="/estrenos">
            {premiere.signup_open ? t('signup_button') : t('signup_premieres_title')}
          </Button>
          <Button component={PreloadLink} href={dashboardHref(premiere)} variant="default">
            {t('ui_view_premiere')}
          </Button>
        </Group>
      </Stack>
    </Card>
  );
}

function TopPlayers({ rows }: { rows: LeaderboardRow[] }) {
  const { t } = useTranslation();
  return (
    <Section title={t('leaderboard_title')}>
      {rows.length < 1 ? (
        <EmptyState message={t('leaderboard_empty')} />
      ) : (
        <Table verticalSpacing="sm">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t('leaderboard_player')}</Table.Th>
              <Table.Th ta="right">{t('leaderboard_titles')}</Table.Th>
              <Table.Th ta="right">{t('player_stat_goals')}</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((row) => (
              <Table.Tr key={row.profile_id}>
                <Table.Td fw={700} style={{ overflowWrap: 'anywhere' }}>
                  {row.name}
                </Table.Td>
                <Table.Td ta="right">{row.titles}</Table.Td>
                <Table.Td ta="right" fw={700}>
                  {row.goals}
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}
      <Button component={PreloadLink} href="/leaderboard" variant="default" w="fit-content">
        {t('ui_view_full_leaderboard')}
      </Button>
    </Section>
  );
}

export default function PublicHomePage() {
  const { t } = useTranslation();
  const home = getHome().data?.data;
  useEffect(() => setTitle(SITE_NAME), []);

  return (
    <PublicLayout>
      {/* Arriba de todo: es lo que un viewer entra a mirar. */}
      <Container size="lg" className={classes.liveSlot}>
        <LiveMatches />
      </Container>
      <Hero current={home?.current_tournament} />

      <Container size="lg" py="xl">
        <Stack gap={48}>
          {home?.next_premiere ? <NextPremiere premiere={home.next_premiere} /> : null}
          {home ? <TopPlayers rows={home.leaderboard ?? []} /> : null}
          <Section title={t('tournaments_public_title')}>
            <TournamentList />
          </Section>
        </Stack>
      </Container>
    </PublicLayout>
  );
}
