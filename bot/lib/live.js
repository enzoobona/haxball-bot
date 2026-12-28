// Informa a la web el partido en juego. Manda enseguida cuando cambia algo (gol, pausa,
// entretiempo) y, si no cambia nada, cada `heartbeatMs` para que se sepa que el bot sigue ahí.
export function createLiveReporter({ getSnapshot, send, remove, heartbeatMs = 5000, now = Date.now }) {
    let last = null;
    let busy = false;
    let failing = false;

    return async function tick() {
        if (busy) return;

        busy = true;

        try {
            const snapshot = getSnapshot();

            if (!snapshot) {
                if (last) {
                    const { matchId } = last;

                    last = null;
                    await remove(matchId);
                }

                return;
            }

            const { matchId, state } = snapshot;
            const key = [matchId, state.score1, state.score2, state.phase, state.running].join(":");

            if (last && last.key === key && now() - last.sentAt < heartbeatMs) return;

            await send(matchId, state);

            last = { matchId, key, sentAt: now() };
            failing = false;
        } catch (error) {
            // Es un extra: no corta el partido ni llena la consola.
            if (!failing) {
                console.error("No se pudo informar el partido en vivo:", error.message);
                failing = true;
            }
        } finally {
            busy = false;
        }
    };
}
