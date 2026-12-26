import { Button, Checkbox, Group, Modal, ScrollArea, Stack, Text, TextInput } from '@mantine/core';
import { IconCopyPlus } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { SWRResponse } from 'swr';

import { TeamCrest } from '@components/shared/team_crest';
import { ReusableTeam, TeamsWithPlayersResponse } from '@openapi';
import { getReusableTeams } from '@services/adapter';
import { importTeams } from '@services/team';

function ImportForm({
  tournament_id,
  swrTeamsResponse,
  close,
}: {
  tournament_id: number;
  swrTeamsResponse: SWRResponse<TeamsWithPlayersResponse>;
  close: () => void;
}) {
  const { t } = useTranslation();
  const swr = getReusableTeams(tournament_id);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const teams: ReusableTeam[] = swr.data?.data ?? [];
  const term = search.trim().toLowerCase();
  const visible = teams.filter((team) => team.name.toLowerCase().includes(term));

  if (swr.isLoading) return <Text c="dimmed">{t('team_import_loading')}</Text>;
  if (teams.length < 1) return <Text>{t('team_import_empty')}</Text>;

  return (
    <Stack>
      <Text size="sm" c="dimmed">
        {t('team_import_description')}
      </Text>
      <TextInput
        aria-label={t('team_import_search')}
        placeholder={t('team_import_search')}
        value={search}
        onChange={(event) => setSearch(event.currentTarget.value)}
      />
      <Checkbox.Group value={selected} onChange={setSelected}>
        <ScrollArea.Autosize mah="45vh">
          <Stack gap="xs">
            {visible.map((team) => (
              <Checkbox.Card key={team.id} value={`${team.id}`} radius="md" p="xs">
                <Group wrap="nowrap" gap="sm">
                  <Checkbox.Indicator />
                  <TeamCrest
                    name={team.name}
                    logoPath={team.logo_path}
                    emoji={team.emoji}
                    size={36}
                  />
                  <div style={{ minWidth: 0 }}>
                    <Text fw={600}>{team.name}</Text>
                    <Text size="xs" c="dimmed">
                      {team.tournament_name}
                    </Text>
                  </div>
                </Group>
              </Checkbox.Card>
            ))}
          </Stack>
        </ScrollArea.Autosize>
      </Checkbox.Group>
      <Button
        fullWidth
        disabled={selected.length < 1}
        loading={saving}
        onClick={async () => {
          setSaving(true);
          const response = await importTeams(tournament_id, selected.map(Number));
          setSaving(false);
          if (response == null) return;
          await swrTeamsResponse.mutate();
          close();
        }}
      >
        {t('team_import_submit', { number: selected.length })}
      </Button>
    </Stack>
  );
}

export default function TeamImportModal({
  tournament_id,
  swrTeamsResponse,
}: {
  tournament_id: number;
  swrTeamsResponse: SWRResponse<TeamsWithPlayersResponse>;
}) {
  const { t } = useTranslation();
  const [opened, setOpened] = useState(false);
  return (
    <>
      <Modal opened={opened} onClose={() => setOpened(false)} title={t('team_import_title')}>
        {opened ? (
          <ImportForm
            tournament_id={tournament_id}
            swrTeamsResponse={swrTeamsResponse}
            close={() => setOpened(false)}
          />
        ) : null}
      </Modal>
      <Button
        variant="default"
        size="md"
        leftSection={<IconCopyPlus size={22} />}
        onClick={() => setOpened(true)}
      >
        {t('team_import_button')}
      </Button>
    </>
  );
}
