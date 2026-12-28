import {
  Badge,
  Button,
  Fieldset,
  Group,
  NumberInput,
  Stack,
  Switch,
  Table,
  Text,
  Textarea,
} from '@mantine/core';
import { DateTimePicker } from '@mantine/dates';
import { useForm } from '@mantine/form';
import { showNotification } from '@mantine/notifications';
import dayjs from 'dayjs';
import { useTranslation } from 'react-i18next';

import { Signup, SignupSettingsBody } from '@openapi';
import { getSignupSettings, getSignups, saveSignupSettings, setSignupStatus } from '@services/fan';

function SettingsForm({
  tournamentId,
  settings,
  onSaved,
}: {
  tournamentId: number;
  settings: SignupSettingsBody;
  onSaved: () => Promise<any>;
}) {
  const { t } = useTranslation();
  const form = useForm({
    initialValues: {
      signup_enabled: settings.signup_enabled,
      signup_capacity: (settings.signup_capacity ?? '') as number | string,
      signup_closes_at:
        settings.signup_closes_at == null
          ? null
          : dayjs(settings.signup_closes_at).format('YYYY-MM-DD HH:mm:ss'),
      announcement: settings.announcement ?? '',
    },
  });

  return (
    <form
      onSubmit={form.onSubmit(async (values) => {
        const saved = await saveSignupSettings(tournamentId, {
          signup_enabled: values.signup_enabled,
          signup_capacity: values.signup_capacity === '' ? null : Number(values.signup_capacity),
          signup_closes_at:
            values.signup_closes_at == null ? null : dayjs(values.signup_closes_at).toISOString(),
          announcement: values.announcement.trim() || null,
        });
        if (saved) {
          await onSaved();
          showNotification({ color: 'green', title: t('signup_saved'), message: '' });
        }
      })}
    >
      <Stack gap="md">
        <Switch
          label={t('signup_enabled_label')}
          {...form.getInputProps('signup_enabled', { type: 'checkbox' })}
        />
        <NumberInput
          label={t('signup_capacity_label')}
          description={t('signup_capacity_description')}
          min={1}
          allowDecimal={false}
          {...form.getInputProps('signup_capacity')}
        />
        <DateTimePicker
          label={t('signup_closes_label')}
          description={t('signup_closes_description')}
          clearable
          {...form.getInputProps('signup_closes_at')}
        />
        <Textarea
          label={t('signup_announcement_label')}
          autosize
          minRows={3}
          maxLength={2000}
          {...form.getInputProps('announcement')}
        />
        <Button type="submit" w="fit-content">
          {t('signup_save')}
        </Button>
      </Stack>
    </form>
  );
}

function SignupList({ tournamentId }: { tournamentId: number }) {
  const { t } = useTranslation();
  const swr = getSignups(tournamentId);
  const signups = swr.data?.data ?? [];

  async function change(signup: Signup, status: Signup['status']) {
    await setSignupStatus(tournamentId, signup.id, { status });
    await swr.mutate();
  }

  if (signups.length === 0) return <Text c="dimmed">{t('signup_list_empty')}</Text>;

  const confirmed = signups.filter((signup) => signup.status === 'CONFIRMED').length;

  return (
    <Stack gap="xs">
      <Text fw={700}>{t('signup_list_summary', { total: signups.length, confirmed })}</Text>
      <Table verticalSpacing="sm">
        <Table.Tbody>
          {signups.map((signup) => (
            <Table.Tr key={signup.id}>
              <Table.Td fw={700} style={{ overflowWrap: 'anywhere' }}>
                {signup.name}
              </Table.Td>
              <Table.Td>
                <Badge variant="light">{t(`signup_tag_${signup.status.toLowerCase()}`)}</Badge>
              </Table.Td>
              <Table.Td>
                <Group gap="xs" justify="flex-end">
                  {signup.status !== 'CONFIRMED' ? (
                    <Button size="xs" color="green" onClick={() => change(signup, 'CONFIRMED')}>
                      {t('signup_confirm')}
                    </Button>
                  ) : null}
                  {signup.status !== 'WAITLIST' ? (
                    <Button size="xs" variant="default" onClick={() => change(signup, 'WAITLIST')}>
                      {t('signup_waitlist')}
                    </Button>
                  ) : null}
                  {signup.status !== 'REJECTED' ? (
                    <Button size="xs" variant="subtle" onClick={() => change(signup, 'REJECTED')}>
                      {t('signup_reject')}
                    </Button>
                  ) : null}
                </Group>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
      <Text size="sm" c="dimmed">
        {t('signup_confirm_note')}
      </Text>
    </Stack>
  );
}

export default function SignupPanel({ tournamentId }: { tournamentId: number }) {
  const { t } = useTranslation();
  const swr = getSignupSettings(tournamentId);
  const settings = swr.data?.data;
  if (settings == null) return null;

  return (
    <Fieldset legend={t('signup_panel_title')} mt="xl" mb="xl">
      <Stack gap="xl">
        <SettingsForm tournamentId={tournamentId} settings={settings} onSaved={swr.mutate} />
        <SignupList tournamentId={tournamentId} />
      </Stack>
    </Fieldset>
  );
}
