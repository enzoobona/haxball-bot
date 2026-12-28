import { Button, ButtonProps, useMantineTheme } from '@mantine/core';
import { IconDownload } from '@tabler/icons-react';
import { useTranslation } from 'react-i18next';

import { downloadChampionImage } from '@components/public/champion_image';
import { teamLogoUrl } from '@components/shared/team_crest';
import { TournamentResult } from '@openapi';
import { SITE_NAME } from '../../config';

export default function ShareChampionButton({
  result,
  tournamentName,
  ...props
}: { result: TournamentResult; tournamentName: string } & ButtonProps) {
  const { t } = useTranslation();
  const theme = useMantineTheme();
  const { champion, runner_up: runnerUp, top_scorer: scorer } = result;
  if (champion == null) return null;

  return (
    <Button
      variant="default"
      leftSection={<IconDownload size={18} />}
      {...props}
      onClick={() =>
        downloadChampionImage({
          tournament: tournamentName,
          title: t('champion_title'),
          champion: champion.name,
          crestUrl: teamLogoUrl(champion.logo_path),
          emoji: champion.emoji,
          lines: [
            ...(runnerUp ? [`${t('ui_runner_up')}: ${runnerUp.name}`] : []),
            ...(scorer ? [t('ui_top_scorer', { name: scorer.name, count: scorer.goals })] : []),
          ],
          site: SITE_NAME,
          fontFamily: theme.headings.fontFamily ?? 'sans-serif',
        })
      }
    >
      {t('share_download')}
    </Button>
  );
}
