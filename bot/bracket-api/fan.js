import { api } from "./api.js";

export async function obtenerResultadoTorneo(tournamentId) {
    const { data } = await api.get(`/tournaments/${tournamentId}/result`);

    return data?.data ?? null;
}

// Últimos partidos terminados, con candidatos a figura y votos. Primero el más reciente.
export async function obtenerFiguras(tournamentId) {
    const { data } = await api.get(`/tournaments/${tournamentId}/mvp`);

    return data?.data ?? [];
}

export async function votarFigura(tournamentId, matchId, auth, playerId) {
    await api.post(`/tournaments/${tournamentId}/matches/${matchId}/mvp_vote/bot`, {
        auth,
        player_id: playerId
    });
}

export async function cerrarProde(tournamentId, matchId) {
    await api.post(`/tournaments/${tournamentId}/matches/${matchId}/prode/close`, {});
}

export async function informarEnVivo(tournamentId, matchId, estado) {
    await api.put(`/tournaments/${tournamentId}/matches/${matchId}/live`, estado);
}

export async function quitarEnVivo(tournamentId, matchId) {
    await api.delete(`/tournaments/${tournamentId}/matches/${matchId}/live`);
}
