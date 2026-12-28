import { normalizeName } from "./authStore.js";

export function championLines(result) {
    if (!result?.champion) return [];

    const lines = [`🏆🎉 ¡${result.champion.name.toUpperCase()} ES EL CAMPEÓN! 🎉🏆`];

    if (result.runner_up) lines.push(`🥈 Subcampeón: ${result.runner_up.name}`);

    if (result.top_scorer) {
        const { name, goals } = result.top_scorer;

        lines.push(`⚽ Goleador: ${name} (${goals} ${goals === 1 ? "gol" : "goles"})`);
    }

    return lines;
}

// Anuncia cada campeón una sola vez. Si el resultado se corrige y deja de haber campeón,
// el próximo se vuelve a anunciar.
export function createChampionAnnouncer({ getResult, announce }) {
    let announced = null;

    return async function announceIfChampion() {
        const result = await getResult();
        const champion = result?.champion?.id ?? null;

        if (champion === null || champion === announced) {
            announced = champion;
            return false;
        }

        announced = champion;
        announce(championLines(result));

        return true;
    };
}

// Busca a quién se quiso votar: nombre completo, o una parte que no sea ambigua.
export function findCandidate(candidates, text) {
    const wanted = normalizeName(text);

    if (!wanted) return { candidate: null, matches: [] };

    for (const test of [
        name => name === wanted,
        name => name.startsWith(wanted),
        name => name.includes(wanted)
    ]) {
        const matches = candidates.filter(candidate => test(normalizeName(candidate.name)));

        if (matches.length > 0) {
            return { candidate: matches.length === 1 ? matches[0] : null, matches };
        }
    }

    return { candidate: null, matches: [] };
}
