import assert from "node:assert/strict";
import { test } from "node:test";

import { createLiveReporter } from "../lib/live.js";

test("en vivo: manda al cambiar, mantiene el latido y borra al terminar", async () => {
    let clock = 0;
    let snapshot = null;
    const calls = [];
    const tick = createLiveReporter({
        getSnapshot: () => snapshot,
        send: async (id, state) => calls.push(`send ${id} ${state.score1}`),
        remove: async id => calls.push(`remove ${id}`),
        now: () => clock
    });
    const state = score1 => ({ score1, score2: 0, phase: "FIRST_HALF", running: true });

    await tick();
    snapshot = { matchId: 7, state: state(0) };
    await tick();
    clock = 2000;
    await tick(); // sin cambios y antes del latido
    snapshot = { matchId: 7, state: state(1) };
    await tick();
    clock = 7500;
    await tick(); // latido
    snapshot = null;
    await tick();
    await tick();

    assert.deepEqual(calls, ["send 7 0", "send 7 1", "send 7 1", "remove 7"]);
});

test("en vivo: un error no corta y se reintenta", async () => {
    let fail = true;
    let sent = 0;
    const tick = createLiveReporter({
        getSnapshot: () => ({ matchId: 1, state: { score1: 0, score2: 0 } }),
        send: async () => {
            if (fail) throw new Error("sin red");
            sent++;
        },
        remove: async () => {}
    });

    await tick();
    fail = false;
    await tick();

    assert.equal(sent, 1);
});
