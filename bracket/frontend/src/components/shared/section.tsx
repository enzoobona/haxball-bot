import { Stack, Text, Title } from '@mantine/core';
import type { ReactNode } from 'react';

export function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Stack component="section" gap="sm">
      <Title order={2} size="h3" c="var(--ui-heading)">
        {title}
      </Title>
      {children}
    </Stack>
  );
}

export function EmptyState({ message }: { message: string }) {
  return (
    <Text c="dimmed" py="lg" ta="center">
      {message}
    </Text>
  );
}
