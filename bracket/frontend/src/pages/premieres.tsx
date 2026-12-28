import { Alert, Card, Container, Group, Skeleton, Stack, Text, Title } from '@mantine/core';
import { IconCalendar } from '@tabler/icons-react';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';

import Countdown from '@components/public/countdown';
import PublicLayout from '@components/public/public_layout';
import SignupBox from '@components/public/signup_box';
import { EmptyState } from '@components/shared/section';
import { DateTime } from '@components/utils/datetime';
import { setTitle } from '@components/utils/util';
import { getBaseApiUrl } from '@services/adapter';
import { getPremieres } from '@services/fan';
import { SITE_NAME } from '../config';

export default function PremieresPage() {
  const { t } = useTranslation();
  const swr = getPremieres();
  const premieres = swr.data?.data;

  useEffect(() => setTitle(`${t('signup_premieres_title')} | ${SITE_NAME}`), [t]);

  return (
    <PublicLayout>
      <Container size="md" py="xl">
        <Stack gap="lg">
          <Title>{t('signup_premieres_title')}</Title>
          {swr.error ? <Alert color="red">{t('internal_server_error')}</Alert> : null}
          {swr.isLoading ? <Skeleton height={240} radius="lg" /> : null}
          {premieres != null && premieres.length === 0 ? (
            <EmptyState message={t('signup_no_premieres')} />
          ) : null}
          {(premieres ?? []).map((premiere) => (
            <Card key={premiere.tournament_id} withBorder radius="lg" p={{ base: 'md', sm: 'xl' }}>
              <Stack gap="md" align="flex-start">
                <Group gap="md" wrap="nowrap">
                  {premiere.logo_path ? (
                    <img
                      src={`${getBaseApiUrl()}/static/tournament-logos/${premiere.logo_path}`}
                      alt=""
                      width={72}
                      height={72}
                      style={{ objectFit: 'contain' }}
                    />
                  ) : null}
                  <Title order={2} style={{ overflowWrap: 'anywhere' }}>
                    {premiere.name}
                  </Title>
                </Group>
                <Countdown until={premiere.start_time} />
                <Group gap={6} c="dimmed">
                  <IconCalendar size={18} />
                  <Text>
                    <DateTime datetime={premiere.start_time} />
                  </Text>
                </Group>
                {premiere.announcement ? (
                  <Text style={{ whiteSpace: 'pre-line' }}>{premiere.announcement}</Text>
                ) : null}
                {premiere.signup_open && premiere.signup_capacity ? (
                  <Text fw={700}>
                    {t('ui_signup_open_capacity', {
                      confirmed: premiere.confirmed_count,
                      capacity: premiere.signup_capacity,
                    })}
                  </Text>
                ) : null}
                <SignupBox premiere={premiere} />
              </Stack>
            </Card>
          ))}
        </Stack>
      </Container>
    </PublicLayout>
  );
}
