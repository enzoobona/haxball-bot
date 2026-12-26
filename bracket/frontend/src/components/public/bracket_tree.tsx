import { Button, Group, Text } from '@mantine/core';
import { useMediaQuery } from '@mantine/hooks';
import { useRef } from 'react';
import { useTranslation } from 'react-i18next';

import { Time } from '@components/utils/datetime';
import { formatStageItemInput } from '@components/utils/stage_item_input';
import { MatchWithDetails, StageItemWithRounds } from '@openapi';
import { TeamCrest } from '@components/shared/team_crest';

import { layoutBracket } from './bracket_layout';
import classes from './bracket_tree.module.css';
import { TeamLink } from './entity_links';

const CARD_HEIGHT = 120;
const ROW_HEIGHT = CARD_HEIGHT + 16;

function roundLabel(t: (key: string) => string, fromEnd: number, fallback: string) {
  const keys = ['ui_round_final', 'ui_round_semis', 'ui_round_quarters', 'ui_round_of_16'];
  return keys[fromEnd] != null ? t(keys[fromEnd]) : fallback;
}

function Card({
  match,
  stageItemsLookup,
  numberById,
}: {
  match: MatchWithDetails;
  stageItemsLookup: any;
  numberById: Map<number, number | null | undefined>;
}) {
  const { t } = useTranslation();
  const s1 = match.stage_item_input1_score;
  const s2 = match.stage_item_input2_score;

  const side = (slot: 1 | 2) => {
    const input = slot === 1 ? match.stage_item_input1 : match.stage_item_input2;
    const from =
      slot === 1
        ? match.stage_item_input1_winner_from_match_id
        : match.stage_item_input2_winner_from_match_id;
    const name = formatStageItemInput(input, stageItemsLookup);
    const [mine, theirs] = slot === 1 ? [s1, s2] : [s2, s1];
    const won = match.played && mine > theirs;

    let label = name;
    if (label == null) {
      label =
        from != null && numberById.get(from) != null
          ? t('ui_winner_of_number', { number: numberById.get(from) })
          : t('ui_team_to_be_defined');
    }

    return (
      <div className={classes.side} data-won={won || undefined} data-empty={!name || undefined}>
        {input != null && 'team' in input && input.team != null ? (
          <TeamCrest
            name={input.team.name}
            logoPath={input.team.logo_path}
            emoji={input.team.emoji}
            size={24}
          />
        ) : null}
        <span className={classes.team} title={label}>
          <TeamLink teamId={input?.team_id}>{label}</TeamLink>
        </span>
        <span className={classes.score}>{match.played ? mine : ''}</span>
      </div>
    );
  };

  return (
    <div className={classes.card}>
      <div className={classes.meta}>
        {match.number != null ? <span>#{match.number}</span> : null}
        {match.start_time != null ? <Time datetime={match.start_time} /> : null}
        {match.court != null ? <span className={classes.court}>{match.court.name}</span> : null}
      </div>
      {side(1)}
      {side(2)}
    </div>
  );
}

export default function BracketTree({
  stageItem,
  stageItemsLookup,
}: {
  stageItem: StageItemWithRounds;
  stageItemsLookup: any;
}) {
  const { t } = useTranslation();
  const scroller = useRef<HTMLDivElement>(null);
  const compact = useMediaQuery('(max-width: 36em)');
  // En un celular se ve una ronda entera y el comienzo de la siguiente.
  const width = compact ? 232 : 272;
  const gap = compact ? 24 : 48;

  const rounds = [...stageItem.rounds]
    .filter((round) => round.matches.length > 0)
    .sort((a, b) => b.matches.length - a.matches.length || a.id - b.id);
  const { nodes, rows } = layoutBracket(rounds);
  const numberById = new Map([...nodes.values()].map((n) => [n.match.id, n.match.number]));

  const x = (column: number) => column * (width + gap);
  const y = (row: number) => row * ROW_HEIGHT;
  const totalWidth = x(rounds.length - 1) + width;
  const height = y(rows - 1) + CARD_HEIGHT;
  const labels = rounds.map((round, i) => roundLabel(t, rounds.length - 1 - i, round.name));

  const goTo = (column: number) =>
    scroller.current?.scrollTo({
      left: x(column),
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
    });

  return (
    <div>
      {rounds.length > 2 ? (
        <Group gap="xs" mb="md">
          {labels.map((label, column) => (
            <Button
              key={rounds[column].id}
              variant="default"
              size="sm"
              onClick={() => goTo(column)}
            >
              {label}
            </Button>
          ))}
        </Group>
      ) : null}

      <div
        ref={scroller}
        className={classes.scroller}
        tabIndex={0}
        role="region"
        aria-label={`${t('bracket_title')}: ${stageItem.name}`}
      >
        <div className={classes.headings} style={{ width: totalWidth }}>
          {labels.map((label, column) => (
            <Text
              key={rounds[column].id}
              component="h2"
              className={classes.heading}
              style={{ left: x(column), width }}
            >
              {label}
            </Text>
          ))}
        </div>

        <div className={classes.canvas} style={{ width: totalWidth, height }}>
          <svg className={classes.lines} width={totalWidth} height={height} aria-hidden>
            {[...nodes.values()]
              .flatMap((parent) =>
                parent.children.map((id) => {
                  const child = nodes.get(id)!;
                  const fromX = x(child.column) + width;
                  const fromY = y(child.row) + CARD_HEIGHT / 2;
                  const toY = y(parent.row) + CARD_HEIGHT / 2;
                  const middle = x(parent.column) - gap / 2;
                  const decided =
                    child.match.played &&
                    child.match.stage_item_input1_score !== child.match.stage_item_input2_score;
                  return {
                    key: `${id}-${parent.match.id}`,
                    d: `M ${fromX} ${fromY} H ${middle} V ${toY} H ${x(parent.column)}`,
                    decided,
                  };
                }),
              )
              // Las líneas decididas se dibujan al final para que no las tapen las otras.
              .sort((a, b) => Number(a.decided) - Number(b.decided))
              .map((line) => (
                <path
                  key={line.key}
                  d={line.d}
                  className={line.decided ? classes.lineDecided : classes.line}
                />
              ))}
          </svg>
          {[...nodes.values()]
            .sort((a, b) => a.column - b.column || a.row - b.row)
            .map((node) => (
              <div
                key={node.match.id}
                className={classes.slot}
                style={{ left: x(node.column), top: y(node.row), width, height: CARD_HEIGHT }}
              >
                <Card
                  match={node.match}
                  stageItemsLookup={stageItemsLookup}
                  numberById={numberById}
                />
              </div>
            ))}
        </div>
      </div>
    </div>
  );
}
