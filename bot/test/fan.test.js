import assert from "node:assert/strict";
import { test } from "node:test";

import { championLines, createChampionAnnouncer, findCandidate } from "../lib/fan.js";

const result = {
    champion: { id: 1, name: "Boca" },
    runner_up: { id: 2, name: "River" },
    top_scorer: { player_id: 3, name: "Juan", goals: 1 }
};

test("campeón: líneas del anuncio", () => {
    assert.deepEqual(championLines(result), [
        "🏆🎉 ¡BOCA ES EL CAMPEÓN! 🎉🏆",
        "🥈 Subcampeón: River",
        "⚽ Goleador: Juan (1 gol)"
    ]);
    assert.deepEqual(championLines({ champion: null }), []);
});

test("campeón: se anuncia una vez, y de nuevo si se corrigió", async () => {
    let current = { champion: null };
    const said = [];
    const announce = createChampionAnnouncer({
        getResult: async () => current,
        announce: lines => said.push(lines[0])
    });

    assert.equal(await announce(), false);
    current = result;
    assert.equal(await announce(), true);
    assert.equal(await announce(), false);
    current = { champion: null };
    await announce();
    current = result;
    assert.equal(await announce(), true);
    assert.equal(said.length, 2);
});

test("figura: nombre sin tildes, parcial y ambiguo", () => {
    const candidates = [{ name: "Martín" }, { name: "Martina" }, { name: "Pedro Gol" }];

    assert.equal(findCandidate(candidates, "martin").candidate.name, "Martín");
    assert.equal(findCandidate(candidates, "gol").candidate.name, "Pedro Gol");
    assert.equal(findCandidate(candidates, "mar").candidate, null);
    assert.equal(findCandidate(candidates, "mar").matches.length, 2);
    assert.deepEqual(findCandidate(candidates, "zzz"), { candidate: null, matches: [] });
    assert.deepEqual(findCandidate(candidates, "  "), { candidate: null, matches: [] });
});
