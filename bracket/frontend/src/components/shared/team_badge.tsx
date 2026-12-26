import { Group, Text } from '@mantine/core';

import { TeamCrest } from './team_crest';

interface TeamBadgeProps {
  name: string;
  emoji?: string | null;
  logoPath?: string | null;
  size?: 'sm' | 'md' | 'lg';
}

const CREST_SIZE = { sm: 24, md: 32, lg: 48 };

export function TeamBadge({ name, emoji, logoPath, size = 'md' }: TeamBadgeProps) {
  return (
    <Group gap="xs" wrap="nowrap" miw={0}>
      <TeamCrest name={name} emoji={emoji} logoPath={logoPath} size={CREST_SIZE[size]} />
      <Text size={size} fw={600} truncate>
        {name}
      </Text>
    </Group>
  );
}
