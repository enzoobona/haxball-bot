import { MultiSelect } from '@mantine/core';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { PlayerProfilePublic, searchProfiles } from '@services/haxball';

/**
 * Lista de jugadores registrados (con cuenta) para elegir varios.
 * La búsqueda se hace en el servidor. Si se pasa `excludeTournamentId`, no se ofrecen los que ya
 * están en ese torneo. El valor son los ids como texto, como pide Mantine.
 */
export default function ProfileMultiSelect({
  value = [],
  onChange,
  error,
  excludeTournamentId,
}: {
  value?: string[];
  onChange: (value: string[]) => void;
  error?: React.ReactNode;
  excludeTournamentId?: number;
}) {
  const { t } = useTranslation();
  const [search, setSearch] = useState('');
  const [options, setOptions] = useState<PlayerProfilePublic[]>([]);
  // Se recuerdan los elegidos para que sigan mostrando su nombre aunque cambie la búsqueda.
  const [picked, setPicked] = useState<Record<string, string>>({});

  useEffect(() => {
    // Pequeña espera para no pedir en cada tecla.
    const timer = setTimeout(async () => {
      setOptions(await searchProfiles(search, excludeTournamentId));
    }, 250);
    return () => clearTimeout(timer);
  }, [search, excludeTournamentId]);

  const labels: Record<string, string> = { ...picked };
  options.forEach((profile) => {
    labels[String(profile.id)] = profile.name;
  });

  return (
    <MultiSelect
      searchable
      clearable
      hidePickedOptions
      label={t('registered_players_label')}
      description={t('registered_players_description')}
      placeholder={t('registered_players_placeholder')}
      nothingFoundMessage={t('registered_players_nothing_found')}
      data={Object.entries(labels)
        .filter(([id]) => value.includes(id) || options.some((o) => String(o.id) === id))
        .map(([id, name]) => ({ value: id, label: name }))}
      value={value}
      onChange={(ids) => {
        setPicked(Object.fromEntries(ids.map((id) => [id, labels[id] ?? id])));
        onChange(ids);
      }}
      searchValue={search}
      onSearchChange={setSearch}
      error={error}
      // La búsqueda ya viene filtrada del servidor: no se filtra de nuevo acá.
      filter={({ options: items }) => items}
    />
  );
}
