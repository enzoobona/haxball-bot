import { Button, Group, Stack, Text } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { useState } from 'react';

import Builder from '@components/builder/builder';
import { CreateStageButtonLarge } from '@components/buttons/create_stage';
import ActivateNextStageModal from '@components/modals/activate_next_stage_modal';
import ActivatePreviousStageModal from '@components/modals/activate_previous_stage_modal';
import GroupsCupModal from '@components/modals/groups_cup_modal';
import { NoContent } from '@components/no_content/empty_table_info';
import { TableSkeletonTwoColumnsSmall } from '@components/utils/skeletons';
import { getTournamentIdFromRouter } from '@components/utils/util';
import { StageWithStageItems } from '@openapi';
import TournamentLayout from '@pages/tournaments/_tournament_layout';
import {
  getAvailableStageItemInputs,
  getRankings,
  getRankingsPerStageItem,
  getStages,
  getTournamentById,
} from '@services/adapter';
import { advanceGroupsCup, getGroupsCup } from '@services/groups_cup';

export default function StagesPage() {
  const { t } = useTranslation();
  const { tournamentData } = getTournamentIdFromRouter();
  const swrStagesResponse = getStages(tournamentData.id);
  const swrRankingsResponse = getRankings(tournamentData.id);
  const swrTournamentResponse = getTournamentById(tournamentData.id);
  const swrAvailableInputsResponse = getAvailableStageItemInputs(tournamentData.id);
  const swrRankingsPerStageItemResponse = getRankingsPerStageItem(tournamentData.id);
  const swrGroupsCupResponse = getGroupsCup(tournamentData.id);
  const [advancing, setAdvancing] = useState(false);
  const tournamentDataFull =
    swrTournamentResponse.data != null ? swrTournamentResponse.data.data : null;
  const rankings = swrRankingsResponse.data != null ? swrRankingsResponse.data.data : [];

  const stages: StageWithStageItems[] =
    swrStagesResponse.data != null ? swrStagesResponse.data.data : [];

  // Se calcula con las fases en pantalla, así se actualiza al cargar cada resultado.
  const groupsCup = swrGroupsCupResponse.data?.data;
  const groupStage = stages.find((stage) => stage.id === groupsCup?.group_stage_id);
  const cupStage = stages.find((stage) => stage.id === groupsCup?.cup_stage_id);
  const pendingMatches = (groupStage?.stage_items ?? [])
    .flatMap((stageItem) => stageItem.rounds)
    .flatMap((round) => round.matches)
    .filter((match) => !match.played).length;

  let content;
  if (
    swrStagesResponse.isLoading ||
    swrTournamentResponse.isLoading ||
    swrAvailableInputsResponse.isLoading ||
    swrRankingsResponse.isLoading
  ) {
    content = <TableSkeletonTwoColumnsSmall />;
  } else if (tournamentDataFull == null) {
    // TODO: show loading icon.
    return null;
  } else if (stages.length < 1) {
    content = (
      <Stack align="center">
        <NoContent title={t('no_matches_title')} description={t('no_matches_description')} />
        <CreateStageButtonLarge
          tournament={tournamentDataFull}
          swrStagesResponse={swrStagesResponse}
        />
        <GroupsCupModal
          tournamentId={tournamentData.id}
          onCreated={() =>
            Promise.all([
              swrStagesResponse.mutate(),
              swrGroupsCupResponse.mutate(),
              swrAvailableInputsResponse.mutate(),
            ])
          }
        />
      </Stack>
    );
  } else {
    content = (
      <>
        <Group grow mt="1rem" maw="30rem">
          <ActivatePreviousStageModal
            tournamentId={tournamentData.id}
            swrStagesResponse={swrStagesResponse}
            swrRankingsPerStageItemResponse={swrRankingsPerStageItemResponse}
          />
          <ActivateNextStageModal
            tournamentId={tournamentData.id}
            swrStagesResponse={swrStagesResponse}
            swrRankingsPerStageItemResponse={swrRankingsPerStageItemResponse}
          />
        </Group>
        {groupStage != null && cupStage != null && !cupStage.is_active && (
          <Group mt="1rem">
            <Button
              color="green"
              loading={advancing}
              disabled={pendingMatches > 0}
              onClick={async () => {
                setAdvancing(true);
                await advanceGroupsCup(tournamentData.id);
                await swrStagesResponse.mutate();
                await swrRankingsPerStageItemResponse.mutate();
                setAdvancing(false);
              }}
            >
              {t('groups_advance_button')}
            </Button>
            {pendingMatches > 0 && (
              <Text c="dimmed">{t('groups_pending_matches', { count: pendingMatches })}</Text>
            )}
          </Group>
        )}
        <Group mt="1rem" align="top">
          <Builder
            tournament={tournamentDataFull}
            swrStagesResponse={swrStagesResponse}
            swrAvailableInputsResponse={swrAvailableInputsResponse}
            swrRankingsPerStageItemResponse={swrRankingsPerStageItemResponse}
            rankings={rankings}
          />
        </Group>
      </>
    );
  }

  return <TournamentLayout tournament_id={tournamentData.id}>{content}</TournamentLayout>;
}
