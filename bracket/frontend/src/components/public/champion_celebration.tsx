import { Button, Group, Modal, Text, Title } from '@mantine/core';
import { useReducedMotion } from '@mantine/hooks';
import { IconRepeat, IconTrophy } from '@tabler/icons-react';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import ShareChampionButton from '@components/public/share_champion_button';
import { TeamCrest } from '@components/shared/team_crest';
import { getResult } from '@services/overview';

import classes from './champion_celebration.module.css';
import Papelitos from './papelitos';

const REPLAY_EVENT = 'champion:replay';

export function replayChampion() {
  window.dispatchEvent(new Event(REPLAY_EVENT));
}

// El almacenamiento puede no estar disponible (modo privado): en ese caso solo se repite.
function wasSeen(key: string) {
  try {
    return localStorage.getItem(key) != null;
  } catch {
    return false;
  }
}

function markSeen(key: string) {
  try {
    localStorage.setItem(key, '1');
  } catch {
    // Sin almacenamiento no hay nada que recordar.
  }
}

/**
 * Festejo del campeón. En la web pública se abre solo una vez por persona (también en vivo,
 * apenas se carga la final). En las pantallas de stream (`stream`) se abre siempre y se repite
 * con la tecla R o con el botón.
 */
export default function ChampionCelebration({
  tournamentId,
  tournamentName,
  stream = false,
}: {
  tournamentId: number;
  tournamentName: string;
  stream?: boolean;
}) {
  const { t } = useTranslation();
  const result = getResult(tournamentId).data?.data;
  const champion = result?.champion;
  const [opened, setOpened] = useState(false);
  // Cambiarlo vuelve a montar la animación desde el principio.
  const [run, setRun] = useState(0);
  const reducedMotion = useReducedMotion();
  const championId = champion?.id;

  const replay = useCallback(() => {
    setRun((n) => n + 1);
    setOpened(true);
  }, []);

  useEffect(() => {
    if (championId == null) {
      setOpened(false);
      return;
    }
    const key = `champion-seen:${tournamentId}:${championId}`;
    if (stream || !wasSeen(key)) {
      replay();
      markSeen(key);
    }
  }, [championId, tournamentId, stream, replay]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (stream && event.key.toLowerCase() === 'r') replay();
    };
    window.addEventListener(REPLAY_EVENT, replay);
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener(REPLAY_EVENT, replay);
      window.removeEventListener('keydown', onKey);
    };
  }, [stream, replay]);

  if (champion == null) return null;

  return (
    <>
      <Modal
        opened={opened}
        onClose={() => setOpened(false)}
        fullScreen
        withCloseButton={false}
        padding={0}
        aria-label={`${t('champion_title')} ${champion.name}`}
        classNames={{ content: classes.content, body: classes.body }}
      >
        <div key={run} className={classes.stage} data-stream={stream || undefined}>
          {reducedMotion ? null : <Papelitos endless={stream} />}
          <Text className={classes.tournament}>{tournamentName}</Text>
          <div className={classes.crest}>
            <TeamCrest
              name={champion.name}
              emoji={champion.emoji}
              logoPath={champion.logo_path}
              size={stream ? 280 : 168}
            />
          </div>
          <Title order={1} className={classes.title}>
            {t('champion_title')}
          </Title>
          <Title order={2} className={classes.name}>
            {champion.name}
          </Title>
          <div className={classes.details}>
            {result?.runner_up ? (
              <Text>
                {t('ui_runner_up')}: <strong>{result.runner_up.name}</strong>
              </Text>
            ) : null}
            {result?.top_scorer ? (
              <Text>
                {t('ui_top_scorer', {
                  name: result.top_scorer.name,
                  count: result.top_scorer.goals,
                })}
              </Text>
            ) : null}
          </div>
          <Group justify="center" className={classes.actions}>
            <Button
              size="md"
              variant="default"
              leftSection={<IconRepeat size={18} />}
              onClick={replay}
            >
              {t('champion_replay')}
            </Button>
            {result ? (
              <ShareChampionButton size="md" result={result} tournamentName={tournamentName} />
            ) : null}
            <Button size="md" onClick={() => setOpened(false)} data-autofocus>
              {t('champion_close')}
            </Button>
          </Group>
        </div>
      </Modal>
      {stream && !opened ? (
        <Button
          className={classes.floating}
          leftSection={<IconTrophy size={18} />}
          onClick={replay}
        >
          {t('champion_replay')}
        </Button>
      ) : null}
    </>
  );
}
