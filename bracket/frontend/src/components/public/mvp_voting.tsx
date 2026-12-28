import { Button, Group, Paper, Progress, SimpleGrid, Stack, Text } from '@mantine/core';
import { IconCheck, IconStar } from '@tabler/icons-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Section } from '@components/shared/section';
import PreloadLink from '@components/utils/link';
import { MvpMatch } from '@openapi';
import { getMvp, voteMvp } from '@services/fan';
import { tokenPresent } from '@services/local_storage';

/** La figura (o figuras, si empatan) según los votos. */
function winners(match: MvpMatch) {
  const candidates = match.candidates ?? [];
  const best = Math.max(0, ...candidates.map((c) => c.votes ?? 0));
  return best === 0 ? [] : candidates.filter((c) => c.votes === best);
}

/**
 * Figura del partido del último partido terminado: mientras está abierta se vota; después queda
 * quién ganó. No muestra nada si todavía no hay partidos o nadie votó.
 */
export default function MvpVoting({ tournamentId }: { tournamentId: number }) {
  const { t } = useTranslation();
  const swr = getMvp(tournamentId);
  const [voting, setVoting] = useState<number | null>(null);
  const match = swr.data?.data?.[0];

  if (match == null || (match.candidates ?? []).length === 0) return null;

  const best = winners(match);
  if (!match.open && best.length === 0) return null;

  const total = match.total_votes ?? 0;

  return (
    <Section title={t('mvp_title')}>
      <Paper withBorder radius="lg" p="md">
        <Stack gap="sm">
          <Text c="dimmed">
            {match.team1.name} {match.score1} - {match.score2} {match.team2.name}
          </Text>
          {!match.open ? (
            <Group gap="sm" wrap="nowrap">
              <IconStar size={32} aria-hidden />
              <Text fw={700} size="xl">
                {best.map((c) => c.name).join(', ')}
              </Text>
            </Group>
          ) : (
            <SimpleGrid cols={{ base: 1, xs: 2 }} spacing="sm">
              {(match.candidates ?? []).map((candidate) => {
                const mine = match.my_player_id === candidate.player_id;
                const share = total > 0 ? Math.round(((candidate.votes ?? 0) / total) * 100) : 0;
                return (
                  <div key={candidate.player_id}>
                    <Button
                      fullWidth
                      justify="space-between"
                      variant={mine ? 'filled' : 'default'}
                      aria-pressed={mine}
                      disabled={!tokenPresent()}
                      loading={voting === candidate.player_id}
                      leftSection={mine ? <IconCheck size={16} /> : null}
                      rightSection={<span>{share}%</span>}
                      onClick={async () => {
                        setVoting(candidate.player_id);
                        await voteMvp(tournamentId, match.match_id, candidate.player_id);
                        await swr.mutate();
                        setVoting(null);
                      }}
                    >
                      {candidate.name}
                    </Button>
                    <Progress value={share} size="xs" mt={4} aria-hidden />
                  </div>
                );
              })}
            </SimpleGrid>
          )}
          {match.open ? (
            <Group justify="space-between">
              <Text size="sm" c="dimmed">
                {t('mvp_votes', { count: total })}
              </Text>
              {tokenPresent() ? null : (
                <Button component={PreloadLink} href="/login" size="xs">
                  {t('mvp_login')}
                </Button>
              )}
            </Group>
          ) : null}
        </Stack>
      </Paper>
    </Section>
  );
}
