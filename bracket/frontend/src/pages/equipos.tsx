import {
  ActionIcon,
  Button,
  FileInput,
  Group,
  Modal,
  Paper,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { IconDownload, IconPencil, IconPhoto, IconPlus, IconTrash } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { TeamCrest } from '@components/shared/team_crest';
import RequestErrorAlert from '@components/utils/error_alert';
import { CatalogTeam } from '@openapi';
import {
  deleteCatalogTeam,
  getCatalogTeams,
  importTournamentTeams,
  saveCatalogTeam,
} from '@services/catalog';
import Layout from './_layout';

function TeamForm({ team, done }: { team: CatalogTeam | null; done: () => Promise<void> }) {
  const { t } = useTranslation();
  const [name, setName] = useState(team?.name ?? '');
  const [kind, setKind] = useState<CatalogTeam['kind']>(team?.kind ?? 'CLUB');
  const [emoji, setEmoji] = useState(team?.emoji ?? '');
  const [image, setImage] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  return (
    <form
      onSubmit={async (event) => {
        event.preventDefault();
        setSaving(true);
        const body = { name: name.trim(), kind, emoji: emoji.trim() || null };
        const response = await saveCatalogTeam(team?.id ?? null, body, image);
        setSaving(false);
        if (response != null) await done();
      }}
    >
      <Stack>
        <TextInput
          label={t('name_input_label')}
          required
          maxLength={60}
          value={name}
          onChange={(event) => setName(event.currentTarget.value)}
          data-autofocus
        />
        <SegmentedControl
          value={kind}
          onChange={(value) => setKind(value as CatalogTeam['kind'])}
          data={[
            { value: 'CLUB', label: t('catalog_kind_club') },
            { value: 'NATIONAL', label: t('catalog_kind_national') },
          ]}
        />
        <FileInput
          label={t('team_logo_input_label')}
          placeholder={t('team_logo_input_placeholder')}
          accept="image/png,image/jpeg,image/webp"
          leftSection={<IconPhoto size={18} />}
          clearable
          value={image}
          onChange={setImage}
        />
        <TextInput
          label={t('catalog_emoji_label')}
          maxLength={8}
          value={emoji}
          onChange={(event) => setEmoji(event.currentTarget.value)}
        />
        <Button type="submit" loading={saving} disabled={name.trim() === ''}>
          {t('save_button')}
        </Button>
      </Stack>
    </form>
  );
}

export default function GeneralTeamsPage() {
  const { t } = useTranslation();
  const swr = getCatalogTeams();
  const [search, setSearch] = useState('');
  // `undefined`: formulario cerrado; `null`: equipo nuevo.
  const [editing, setEditing] = useState<CatalogTeam | null | undefined>(undefined);
  const [deleting, setDeleting] = useState<CatalogTeam | null>(null);
  const [importing, setImporting] = useState(false);

  const all: CatalogTeam[] = swr.data?.data ?? [];
  const term = search.trim().toLowerCase();
  const visible = all.filter((team) => team.name.toLowerCase().includes(term));

  return (
    <Layout>
      <Group justify="space-between" mb="xs">
        <Title>{t('catalog_title')}</Title>
        <Group>
          <Button
            variant="default"
            loading={importing}
            leftSection={<IconDownload size={18} />}
            onClick={async () => {
              setImporting(true);
              await importTournamentTeams();
              await swr.mutate();
              setImporting(false);
            }}
          >
            {t('catalog_import_button')}
          </Button>
          <Button leftSection={<IconPlus size={18} />} onClick={() => setEditing(null)}>
            {t('catalog_new_button')}
          </Button>
        </Group>
      </Group>
      <Text c="dimmed" mb="md">
        {t('catalog_description')}
      </Text>
      {swr.error ? <RequestErrorAlert error={swr.error} /> : null}
      <TextInput
        aria-label={t('team_import_search')}
        placeholder={t('team_import_search')}
        value={search}
        onChange={(event) => setSearch(event.currentTarget.value)}
        mb="md"
      />
      {!swr.isLoading && all.length < 1 ? <Text>{t('catalog_empty')}</Text> : null}
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
        {visible.map((team) => (
          <Paper key={team.id} withBorder radius="md" p="sm">
            <Group wrap="nowrap">
              <TeamCrest
                name={team.name}
                logoPath={team.image_path}
                emoji={team.emoji}
                folder="catalog-images"
                size={48}
              />
              <div style={{ flex: 1, minWidth: 0 }}>
                <Text fw={700} lineClamp={2}>
                  {team.name}
                </Text>
                <Text size="xs" c="dimmed">
                  {t('catalog_tournament_count', { count: team.tournament_count })}
                </Text>
              </div>
              <ActionIcon
                variant="default"
                size="lg"
                aria-label={`${t('catalog_edit')} ${team.name}`}
                onClick={() => setEditing(team)}
              >
                <IconPencil size={18} />
              </ActionIcon>
              <ActionIcon
                variant="default"
                size="lg"
                aria-label={`${t('catalog_delete')} ${team.name}`}
                onClick={() => setDeleting(team)}
              >
                <IconTrash size={18} />
              </ActionIcon>
            </Group>
          </Paper>
        ))}
      </SimpleGrid>

      <Modal
        opened={editing !== undefined}
        onClose={() => setEditing(undefined)}
        title={editing == null ? t('catalog_new_button') : t('catalog_edit')}
      >
        {editing !== undefined ? (
          <TeamForm
            team={editing}
            done={async () => {
              await swr.mutate();
              setEditing(undefined);
            }}
          />
        ) : null}
      </Modal>

      <Modal
        opened={deleting != null}
        onClose={() => setDeleting(null)}
        title={`${t('catalog_delete')} ${deleting?.name ?? ''}`}
      >
        <Text mb="md">{t('catalog_delete_warning')}</Text>
        <Button
          fullWidth
          onClick={async () => {
            if (deleting == null) return;
            await deleteCatalogTeam(deleting.id);
            await swr.mutate();
            setDeleting(null);
          }}
        >
          {t('catalog_delete')}
        </Button>
      </Modal>
    </Layout>
  );
}
