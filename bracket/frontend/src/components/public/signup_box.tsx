import { Alert, Button, Group, Text } from '@mantine/core';
import { IconCheck } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import PreloadLink from '@components/utils/link';
import { Premiere } from '@openapi';
import { cancelSignup, getMySignup, getPremieres, signUp } from '@services/fan';
import { getMyHaxball } from '@services/haxball';
import { tokenPresent } from '@services/local_storage';

const STATUS_COLOR = {
  PENDING: 'yellow',
  CONFIRMED: 'green',
  WAITLIST: 'orange',
  REJECTED: 'gray',
} as const;

function LoggedInSignup({ premiere }: { premiere: Premiere }) {
  const { t } = useTranslation();
  const mine = getMySignup(premiere.tournament_id);
  const premieres = getPremieres();
  const profile = getMyHaxball();
  const [loading, setLoading] = useState(false);
  const signup = mine.data?.data;

  async function run(action: () => Promise<boolean>) {
    setLoading(true);
    await action();
    await Promise.all([mine.mutate(), premieres.mutate()]);
    setLoading(false);
  }

  if (mine.data == null || profile.data == null) return null;

  if (signup != null) {
    return (
      <Alert color={STATUS_COLOR[signup.status]} icon={<IconCheck />} w="100%">
        <Group justify="space-between">
          <Text fw={700}>{t(`signup_status_${signup.status.toLowerCase()}`)}</Text>
          {signup.status === 'REJECTED' ? null : (
            <Button
              size="xs"
              variant="default"
              loading={loading}
              onClick={() => run(() => cancelSignup(premiere.tournament_id))}
            >
              {t('signup_cancel_button')}
            </Button>
          )}
        </Group>
      </Alert>
    );
  }

  if (!premiere.signup_open) return null;

  if (profile.data.data.profile == null) {
    return (
      <Button component={PreloadLink} href="/jugador">
        {t('signup_create_player_first')}
      </Button>
    );
  }

  return (
    <Button size="md" loading={loading} onClick={() => run(() => signUp(premiere.tournament_id))}>
      {t('signup_button')}
    </Button>
  );
}

export default function SignupBox({ premiere }: { premiere: Premiere }) {
  const { t } = useTranslation();
  if (tokenPresent()) return <LoggedInSignup premiere={premiere} />;
  if (!premiere.signup_open) return null;

  return (
    <Group gap="sm">
      <Button component={PreloadLink} href="/create-account">
        {t('signup_create_account')}
      </Button>
      <Button component={PreloadLink} href="/login" variant="default">
        {t('public_login')}
      </Button>
    </Group>
  );
}
