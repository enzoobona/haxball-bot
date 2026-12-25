# Plan de trabajo: Torneos de Haxball

Este archivo va en la raíz del repositorio. Cada instancia de Claude lo lee antes de empezar.

## Proyecto
- `bracket/backend`: Python, FastAPI, Postgres, migraciones con Alembic.
- `bracket/frontend`: React 19, Mantine 8, Vite, pnpm. Textos en `public/locales/es/common.json`.
- `bot`: sala de Haxball en Node.
- Público: viewers de un streamer que organiza torneos de Haxball.
- Estado al 25/12/2026: con la carpeta `public`, el frontend compila y pasa `typecheck`.

## Decisiones ya tomadas
| Tema | Decisión |
| --- | --- |
| Desempate | Puntos, DG, goles a favor, partido entre sí. Mismo criterio en la tabla y en la clasificación |
| Puntos | 3 / 1 / 0, solo en torneos nuevos |
| Grupos + copa | Asistente. Mejores terceros opcional. Sorteo al azar. Se pasa a la copa con un botón |
| Tercer puesto | Futuro. No implementar ahora, pero no cerrar la puerta en el modelo |
| Equipos | Catálogo de clubes y selecciones que el admin carga desde la web. Imagen en la web, emoji en la sala |
| Estrenos | Página de anuncio con cuenta regresiva. Inscripción individual con cuenta |
| Cupo | Opcional, con lista de espera. El admin confirma |
| Equipos del torneo | Se arman a mano |
| Datos extra / Discord | Ninguno por ahora |
| Campeón | Animación en la página pública y en las pantallas de stream, con opción de repetir |
| Qué muestra | Campeón, subcampeón y goleador. El bot lo anuncia en la sala |

## Requerimientos nuevos (propuesta, falta confirmar)
### Leaderboard general
Solo jugadores con cuenta. Visible sin iniciar sesión. Columnas: títulos, PJ, V, E, D, goles, asistencias.
Orden inicial por goles, reordenable. Histórico completo y filtro por torneo.
Sale de la tabla `players` agrupada por `profile_id`. Los títulos dependen de la detección de campeón.

### Vista de torneo
- Portada del torneo: próximo partido, últimos resultados, goleadores y campeón.
- Llave dibujada como árbol, con líneas entre rondas. Hoy son columnas de tarjetas con scroll.
- Tabla de grupos que marque quién está clasificando.
- Pensada primero para celular.
- Marcador en vivo: fuera de alcance salvo que se confirme. El bot solo envía el resultado al terminar.

### UI/UX general
- Marca: negro, rojo y crema, tomados del emblema.
- Portada con torneo actual, próximo estreno y leaderboard.
- `logo.svg` pesa 1,7 MB y se usa como favicon y en la cabecera: optimizar.
- El JS principal pesa 1,2 MB (379 KB comprimido): separar las pantallas de admin.
- Contraste, foco visible, áreas táctiles y `prefers-reduced-motion`.

## Reparto entre instancias

### Fase 0: base (una instancia, sola)
1. Repositorio con el proyecto completo, incluida `bracket/frontend/public`. Sin archivos `.env`.
2. **Todas** las migraciones y cambios de `schema.py` de este plan.
3. Endpoints nuevos definidos con sus modelos (pueden devolver vacío) y cliente OpenAPI regenerado.
4. Colores, tipografías y componentes compartidos.

### Fase 1: en paralelo (una rama cada una)
| Instancia | Tarea | Carpetas principales |
| --- | --- | --- |
| A. Competencia | DG, desempates, puntos 3/1/0, asistente grupos + copa | `backend/logic`, pantallas de admin de fases |
| B. Inscripciones | Catálogo de equipos, estrenos, preinscripción, lista de espera | rutas y páginas nuevas |
| C. Leaderboard | Consulta, endpoint y página | `sql/profiles.py`, página nueva |
| D. UI/UX | Portada, vista de torneo, árbol, rendimiento | `components/public`, `components/dashboard` |

### Fase 2: cierre
- Animación de campeón y anuncio del bot (necesita A y D).
- Integración y revisión por una instancia que no haya escrito el código.

### Reglas para evitar conflictos
- Solo la fase 0 crea migraciones. Si hace falta otra, se avisa antes.
- En `common.json`, cada instancia agrega sus claves con prefijo propio (`groups_`, `signup_`, `leaderboard_`, `ui_`).
- En `main.tsx` solo se agregan rutas; no se reordena.
- El tema (`theme.ts`) lo cambian solo la fase 0 y la instancia D.
- Antes de entregar: tests del backend, `pnpm run typecheck` y `pnpm run build`.

## Mensajes para pegar en cada instancia
**Fase 0:** Leé PLAN.md y hacé la Fase 0. Trabajá en la rama `base`. No implementes la lógica de las features.

**A:** Leé PLAN.md y hacé la tarea A en la rama `competencia`, partiendo de `base`. Respetá las reglas de conflictos.

**B:** Leé PLAN.md y hacé la tarea B en la rama `inscripciones`, partiendo de `base`. Respetá las reglas de conflictos.

**C:** Leé PLAN.md y hacé la tarea C en la rama `leaderboard`, partiendo de `base`. Respetá las reglas de conflictos.

**D:** Leé PLAN.md y hacé la tarea D en la rama `ui`, partiendo de `base`. Usá las skills de diseño que tengas. Respetá las reglas de conflictos.

**Cierre:** Leé PLAN.md, uní las ramas, hacé la Fase 2 y revisá todo con los tests.

## Fase 0: hecha (rama `base`)
- Migración `a1b2c3d4e5f6`: tablas `catalog_teams`, `tournament_signups`, `group_cup_settings`, `tournament_results`; columnas de inscripción en `tournaments` y `teams.catalog_team_id`.
- Rutas en `routes/{leaderboard,catalog,signups,groups_cup,overview}.py`. Las lecturas devuelven vacío y las escrituras responden 501.
- Modelos en `models/db/features.py`. Al cambiarlos: `uv run ./cli.py generate-openapi` y `pnpm run openapi-ts`.
- `openapi-ts` formatea todo el frontend: descartar los cambios fuera de `src/openapi` que no sean de la tarea.
- `components/shared`: `TeamBadge`, `Section`, `EmptyState`. Color `cream` en `theme.ts`.
- Pendiente de A: puntos 3/1/0 al crear el ranking.
- Pendiente de B y D: filtrar por `dashboard_public` en `/premieres` y `/home`. De C: decidir si `/leaderboard` incluye torneos privados.
- `mypy` ya traía 2 errores en `routes/matches.py`.
