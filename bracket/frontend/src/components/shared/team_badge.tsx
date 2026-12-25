import { Avatar, Group, Text } from '@mantine/core';

interface TeamBadgeProps {
  name: string;
  emoji?: string | null;
  imageUrl?: string | null;
  size?: 'sm' | 'md' | 'lg';
}

export function TeamBadge({ name, emoji, imageUrl, size = 'md' }: TeamBadgeProps) {
  return (
    <Group gap="xs" wrap="nowrap" miw={0}>
      <Avatar src={imageUrl} alt="" size={size} radius="sm" color="cream">
        {emoji || name.slice(0, 2)}
      </Avatar>
      <Text size={size} fw={600} truncate>
        {name}
      </Text>
    </Group>
  );
}
