import { ActionIcon, Anchor, Button, Container, Group } from '@mantine/core';
import { IconBrandDiscord, IconBrandKick, IconLock, IconUser } from '@tabler/icons-react';
import { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { DashboardFooter } from '@components/dashboard/footer';
import { Brand } from '@components/navbar/_brand';
import { ColorSchemeToggle } from '@components/utils/color_scheme_toggle';
import PreloadLink from '@components/utils/link';
import { getSessionRole } from '@services/local_storage';
import { DISCORD_URL, STREAM_URL } from '../../config';
import classes from './public_layout.module.css';

export function PublicHeader() {
  const { t } = useTranslation();
  const role = getSessionRole();

  return (
    <header className={`${classes.header} ui-pitch`}>
      <Container size="lg" className={classes.inner}>
        <Brand />
        <Group gap="xs" wrap="nowrap">
          {STREAM_URL ? (
            <ActionIcon
              component="a"
              href={STREAM_URL}
              target="_blank"
              rel="noreferrer"
              size={36}
              color="green"
              variant="filled"
              aria-label={t('public_watch_stream')}
              title={t('public_watch_stream')}
            >
              <IconBrandKick size={18} />
            </ActionIcon>
          ) : null}
          {DISCORD_URL ? (
            <ActionIcon
              component="a"
              href={DISCORD_URL}
              target="_blank"
              rel="noreferrer"
              size={36}
              variant="filled"
              className={classes.discord}
              aria-label={t('public_join_discord')}
              title={t('public_join_discord')}
            >
              <IconBrandDiscord size={18} />
            </ActionIcon>
          ) : null}
          <ColorSchemeToggle />
          {role === 'ADMIN' ? (
            <Anchor
              component={PreloadLink}
              href="/"
              c="dimmed"
              size="xs"
              className={classes.admin}
              visibleFrom="sm"
            >
              <IconLock size={12} style={{ marginRight: 4 }} />
              {t('public_admin_access')}
            </Anchor>
          ) : (
            <Button
              component={PreloadLink}
              href={role === 'USER' ? '/jugador' : '/login'}
              size="xs"
              variant={role === 'USER' ? 'filled' : 'default'}
              leftSection={<IconUser size={14} />}
            >
              {role === 'USER' ? t('public_my_player') : t('public_login')}
            </Button>
          )}
        </Group>
      </Container>
    </header>
  );
}

export default function PublicLayout({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className={`${classes.page} ui-public`}>
      <a href="#contenido" className={classes.skip}>
        {t('ui_skip_to_content')}
      </a>
      <PublicHeader />
      <main id="contenido" tabIndex={-1} className={classes.main}>
        {children}
      </main>
      <DashboardFooter />
    </div>
  );
}
