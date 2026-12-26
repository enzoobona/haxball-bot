import { Alert, Button, Modal, MultiSelect, NumberInput, Stack, Switch } from '@mantine/core';
import { IconAlertCircle, IconTournament } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { getTeams } from '@services/adapter';
import { createGroupsCup } from '@services/groups_cup';

const CUP_SIZES = [2, 4, 8, 16, 32];

export default function GroupsCupModal({
  tournamentId,
  onCreated,
}: {
  tournamentId: number;
  onCreated: () => Promise<unknown>;
}) {
  const { t } = useTranslation();
  const [opened, setOpened] = useState(false);
  const [saving, setSaving] = useState(false);
  const [groupCount, setGroupCount] = useState(2);
  const [qualifiers, setQualifiers] = useState(2);
  const [useThirds, setUseThirds] = useState(false);
  const [thirds, setThirds] = useState(1);
  // null: todavía no se tocó la selección, van todos los equipos activos.
  const [selected, setSelected] = useState<string[] | null>(null);

  const teams = getTeams(opened ? tournamentId : undefined).data?.data.teams ?? [];
  const teamIds = selected ?? teams.filter((team) => team.active).map((team) => `${team.id}`);

  // Mismas reglas que valida el backend.
  const bestThirds = useThirds ? thirds : 0;
  const smallestGroup = Math.floor(teamIds.length / groupCount);
  const cupSize = groupCount * qualifiers + bestThirds;
  let error: string | null = null;
  if (smallestGroup < 2) error = t('groups_error_small');
  else if (qualifiers > smallestGroup) error = t('groups_error_qualifiers');
  else if (useThirds && bestThirds >= groupCount) error = t('groups_error_thirds_count');
  else if (useThirds && qualifiers + 1 > smallestGroup) error = t('groups_error_thirds_teams');
  else if (!CUP_SIZES.includes(cupSize)) error = t('groups_error_cup_size', { count: cupSize });

  return (
    <>
      <Modal opened={opened} onClose={() => setOpened(false)} title={t('groups_wizard_title')}>
        <Stack>
          <MultiSelect
            label={t('groups_teams_label', { count: teamIds.length })}
            data={teams.map((team) => ({ value: `${team.id}`, label: team.name }))}
            value={teamIds}
            onChange={setSelected}
            searchable
          />
          <NumberInput
            label={t('groups_count_label')}
            min={2}
            max={16}
            allowDecimal={false}
            value={groupCount}
            onChange={(value) => setGroupCount(Number(value) || 2)}
          />
          <NumberInput
            label={t('groups_qualifiers_label')}
            min={1}
            max={8}
            allowDecimal={false}
            value={qualifiers}
            onChange={(value) => setQualifiers(Number(value) || 1)}
          />
          <Switch
            label={t('groups_thirds_switch')}
            checked={useThirds}
            onChange={(event) => setUseThirds(event.currentTarget.checked)}
          />
          {useThirds && (
            <NumberInput
              label={t('groups_thirds_label')}
              description={t('groups_thirds_description')}
              min={1}
              allowDecimal={false}
              value={thirds}
              onChange={(value) => setThirds(Number(value) || 1)}
            />
          )}
          <Alert icon={<IconAlertCircle size={16} />} color={error == null ? 'gray' : 'red'}>
            {error ?? t('groups_summary', { groups: groupCount, cup: cupSize })}
          </Alert>
          <Button
            disabled={error != null}
            loading={saving}
            onClick={async () => {
              setSaving(true);
              const response = await createGroupsCup(tournamentId, {
                group_count: groupCount,
                qualifiers_per_group: qualifiers,
                best_thirds: bestThirds,
                team_ids: teamIds.map(Number),
              });
              setSaving(false);
              if (response != null) {
                await onCreated();
                setOpened(false);
              }
            }}
          >
            {t('groups_create_button')}
          </Button>
        </Stack>
      </Modal>

      <Button size="md" leftSection={<IconTournament size={24} />} onClick={() => setOpened(true)}>
        {t('groups_wizard_button')}
      </Button>
    </>
  );
}
