import { Button, Checkbox, Group, Modal, ScrollArea, Stack, Text, TextInput } from '@mantine/core';
import { IconPlus } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { SWRResponse } from 'swr';

import { TeamCrest } from '@components/shared/team_crest';
import PreloadLink from '@components/utils/link';
import { CatalogTeam, TeamsWithPlayersResponse } from '@openapi';
import { addCatalogTeams, getAvailableCatalogTeams } from '@services/catalog';

function Picker({
  tournament_id,
  swrTeamsResponse,
  canCreate,
  close,
}: {
  tournament_id: number;
  swrTeamsResponse: SWRResponse<TeamsWithPlayersResponse>;
  canCreate: boolean;
  close: () => void;
}) {
  const { t } = useTranslation();
  const swr = getAvailableCatalogTeams(tournament_id);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const teams: CatalogTeam[] = swr.data?.data ?? [];
  const term = search.trim().toLowerCase();
  const visible = teams.filter((team) => team.name.toLowerCase().includes(term));
  const manage = canCreate ? (
    <Button component={PreloadLink} href="/equipos" variant="default">
      {t('catalog_manage_button')}
    </Button>
  ) : null;

  if (swr.isLoading) return <Text c="dimmed">{t('team_import_loading')}</Text>;
  if (teams.length < 1) {
    return (
      <Stack>
        <Text>{t('team_import_empty')}</Text>
        {manage}
      </Stack>
    );
  }

  return (
    <Stack>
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
                    logoPath={team.image_path}
                    emoji={team.emoji}
                    folder="catalog-images"
                    size={36}
                  />
                  <Text fw={600}>{team.name}</Text>
                </Group>
              </Checkbox.Card>
            ))}
          </Stack>
        </ScrollArea.Autosize>
      </Checkbox.Group>
      <Button
        disabled={selected.length < 1}
        loading={saving}
        onClick={async () => {
          setSaving(true);
          const response = await addCatalogTeams(tournament_id, selected.map(Number));
          setSaving(false);
          if (response == null) return;
          await swrTeamsResponse.mutate();
          close();
        }}
      >
        {t('team_import_submit', { number: selected.length })}
      </Button>
      {manage}
    </Stack>
  );
}

export default function TeamCatalogModal({
  tournament_id,
  swrTeamsResponse,
  canCreate,
}: {
  tournament_id: number;
  swrTeamsResponse: SWRResponse<TeamsWithPlayersResponse>;
  canCreate: boolean;
}) {
  const { t } = useTranslation();
  const [opened, setOpened] = useState(false);
  return (
    <>
      <Modal opened={opened} onClose={() => setOpened(false)} title={t('team_import_button')}>
        {opened ? (
          <Picker
            tournament_id={tournament_id}
            swrTeamsResponse={swrTeamsResponse}
            canCreate={canCreate}
            close={() => setOpened(false)}
          />
        ) : null}
      </Modal>
      <Button size="md" leftSection={<IconPlus size={22} />} onClick={() => setOpened(true)}>
        {t('team_import_button')}
      </Button>
    </>
  );
}
