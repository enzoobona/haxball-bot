import { Stack, Tabs } from '@mantine/core';
import { IconBrackets } from '@tabler/icons-react';
import React from 'react';
import { useTranslation } from 'react-i18next';

import { DashboardShell, getTournamentHeadTitle } from '@components/dashboard/layout';
import { NoContent } from '@components/no_content/empty_table_info';
import BracketTree from '@components/public/bracket_tree';
import MatchCard from '@components/public/match_card';
import { Section } from '@components/shared/section';
import { TableSkeletonTwoColumns } from '@components/utils/skeletons';
import { responseIsValid, setTitle } from '@components/utils/util';
import { StageItemWithRounds, StageWithStageItems } from '@openapi';
import { getStagesLive } from '@services/adapter';
import { getTournamentResponseByEndpointName } from '@services/dashboard';
import { getMatchLookup, getStageItemLookup } from '@services/lookups';

function StageItemView({
  stageItem,
  swrStagesResponse,
}: {
  stageItem: StageItemWithRounds;
  swrStagesResponse: any;
}) {
  const stageItemsLookup = getStageItemLookup(swrStagesResponse);
  if (stageItem.type === 'SINGLE_ELIMINATION') {
    return <BracketTree stageItem={stageItem} stageItemsLookup={stageItemsLookup} />;
  }

  // Grupos y suizo no tienen árbol: se listan los partidos por ronda.
  const matchesLookup = getMatchLookup(swrStagesResponse);
  return (
    <Stack gap="lg">
      {[...stageItem.rounds]
        .filter((round) => round.matches.length > 0)
        .sort((r1, r2) => r1.name.localeCompare(r2.name, undefined, { numeric: true }))
        .map((round) => (
          <Section key={round.id} title={round.name}>
            {round.matches.map((match) => (
              <MatchCard
                key={match.id}
                data={matchesLookup[match.id]}
                stageItemsLookup={stageItemsLookup}
                matchesLookup={matchesLookup}
              />
            ))}
          </Section>
        ))}
    </Stack>
  );
}

export default function DashboardBracketPage() {
  const { t } = useTranslation();
  const tournamentDataFull = getTournamentResponseByEndpointName();
  const tournamentValid = !React.isValidElement(tournamentDataFull);
  const swrStagesResponse = getStagesLive(tournamentValid ? tournamentDataFull.id : null);

  if (!tournamentValid) {
    return tournamentDataFull;
  }
  setTitle(`${t('bracket_title')} | ${getTournamentHeadTitle(tournamentDataFull)}`);

  const stageItems: StageItemWithRounds[] = responseIsValid(swrStagesResponse)
    ? swrStagesResponse
        .data!.data.flatMap((stage: StageWithStageItems) => stage.stage_items)
        .filter((item: StageItemWithRounds) => item.rounds.some((r) => r.matches.length > 0))
        .sort(
          (a: StageItemWithRounds, b: StageItemWithRounds) =>
            Number(b.type === 'SINGLE_ELIMINATION') - Number(a.type === 'SINGLE_ELIMINATION') ||
            a.id - b.id,
        )
    : [];

  let content: React.ReactNode;
  if (!responseIsValid(swrStagesResponse)) {
    content = <TableSkeletonTwoColumns />;
  } else if (stageItems.length < 1) {
    content = (
      <NoContent
        title={t('public_no_bracket_title')}
        description={t('public_no_bracket_description')}
        icon={<IconBrackets size={96} stroke={1.2} />}
      />
    );
  } else if (stageItems.length === 1) {
    content = <StageItemView stageItem={stageItems[0]} swrStagesResponse={swrStagesResponse} />;
  } else {
    content = (
      <Tabs defaultValue={`${stageItems[0].id}`} keepMounted={false}>
        <Tabs.List style={{ flexWrap: 'nowrap', overflowX: 'auto' }} mb="md">
          {stageItems.map((item) => (
            <Tabs.Tab key={item.id} value={`${item.id}`} style={{ flexShrink: 0 }}>
              {item.name}
            </Tabs.Tab>
          ))}
        </Tabs.List>
        {stageItems.map((item) => (
          <Tabs.Panel key={item.id} value={`${item.id}`}>
            <StageItemView stageItem={item} swrStagesResponse={swrStagesResponse} />
          </Tabs.Panel>
        ))}
      </Tabs>
    );
  }

  return (
    <DashboardShell tournamentData={tournamentDataFull} size="lg">
      <Stack>{content}</Stack>
    </DashboardShell>
  );
}
