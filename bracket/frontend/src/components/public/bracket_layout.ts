import { MatchWithDetails, RoundWithMatches } from '@openapi';

export interface BracketNode {
  match: MatchWithDetails;
  column: number;
  /** Posición vertical en "filas": cada partido sin partidos previos ocupa una. */
  row: number;
  children: number[];
}

/** Ubica cada partido de una eliminación: cada ronda es una columna y cada cruce queda
 * centrado entre los dos partidos que lo alimentan. */
export function layoutBracket(rounds: RoundWithMatches[]) {
  const nodes = new Map<number, BracketNode>();
  rounds.forEach((round, column) => {
    round.matches.forEach((match) => nodes.set(match.id, { match, column, row: 0, children: [] }));
  });

  const referenced = new Set<number>();
  nodes.forEach((node) => {
    node.children = [
      node.match.stage_item_input1_winner_from_match_id,
      node.match.stage_item_input2_winner_from_match_id,
    ].filter((id): id is number => id != null && nodes.has(id));
    node.children.forEach((id) => referenced.add(id));
  });

  let rows = 0;
  const place = (id: number): number => {
    const node = nodes.get(id)!;
    if (node.children.length === 0) {
      node.row = rows;
      rows += 1;
    } else {
      const childRows = node.children.map(place);
      node.row = childRows.reduce((sum, row) => sum + row, 0) / childRows.length;
    }
    return node.row;
  };

  [...nodes.values()]
    .filter((node) => !referenced.has(node.match.id))
    .sort((a, b) => b.column - a.column || a.match.id - b.match.id)
    .forEach((node) => place(node.match.id));

  return { nodes, rows };
}
