# The Last Watchman · El último sereno

[![Test & deploy](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml/badge.svg)](https://github.com/Kenrou7/rpg-survival-game/actions/workflows/deploy.yml)

**Jugar:** https://rpg-survival-game.pages.dev (Cloudflare Pages)

Survivors-like en Python con [pygame-ce](https://pyga.me/), jugable en el navegador gracias a [pygbag](https://github.com/pygame-web/pygbag). En español e inglés: los textos están en `game/i18n/` (`es.py`, `en.py`) y se validan al arrancar (si a un idioma le falta o le sobra una clave, falla).

Un sereno de época recorre una necrópolis en ruinas; la luz de su farol es lo único que lo protege de los muertos que salen de la niebla. Todo se dibuja de forma procedural (sin assets externos); la guía de estilo está en [`docs/estetica.md`](docs/estetica.md).

| Menú | Partida |
|------|---------|
| ![Menú de inicio](docs/menu.png) | ![Partida con HUD](docs/gameplay.png) |

## Progresión

Hay tres niveles distintos:

- **Nivel de juego** (arriba al centro, con su barra): qué tan adentro de la necrópolis estás. Sube al matar la cuota de enemigos del nivel: 7 kills en los niveles 1 a 10, 14 en el 11 a 20, y así (+7 cada 10 niveles). Cada nivel trae una cantidad fija de enemigos (la cuota más un margen); al completarlo mueren los que quedan, el botín vuela hacia el jugador y aparece el cartel "Nivel N" antes del siguiente. Define qué enemigos salen (arqueros desde el 3, lobos desde el 6, gólems desde el 8), cada cuánto y qué tan fuertes son (vida, daño y velocidad, con tope). Los niveles múltiplos de 10 son de jefe: no se pasan hasta matarlo.
- **Nivel de jugador** (arriba a la derecha, barra de XP): sube juntando almas y da a elegir mejoras.
- **Nivel de cada mejora**: cuántas veces se eligió.

Los valores están en `game/wave_defs.py`. El timer es solo una estadística.

## Habilidades

Además del disparo automático, el sereno tiene **un espacio por habilidad**, cada uno con su tecla (`Q`, `W`, `E`; `R` para una cuarta). Cada una apunta sola; el jugador decide cuándo usarla y después recarga. Los íconos van arriba a la izquierda, debajo de la vida: muestran la tecla, los segundos de recarga que faltan y el nivel de la habilidad.

- **Bobina de descarga** (8 s): rayo al enemigo más cercano que salta en cadena a hasta 4 enemigos; los daña y los aturde 1,5 s (no se mueven ni atacan).
- **Mortero de aceite** (12 s): frasco en parábola a la zona con más enemigos entre 250 y 600 px; no choca en vuelo, explota en área y deja un charco de fuego 4 s.
- **Campana del sereno** (10 s): onda alrededor del jugador que empuja a los enemigos y hace poco daño. Sirve para salir de un rodeo.

Toda partida arranca con la **bobina**. Las otras se consiguen al **vencer un jefe**: se elige 1 de 2 entre una habilidad nueva o subir de nivel una que ya se tiene.

**Niveles de habilidad:** cada 5 niveles de jugador aparece la pantalla "Subí una habilidad" y se elige cuál sube (si coincide con una mejora de nivel, van una después de la otra). Cada nivel suma daño (un % del daño base) y una mejora propia: la bobina salta a un enemigo más, el mortero gana radio de explosión y de fuego, la campana gana empuje y radio. Sin tope. Los valores están en `game/skill_defs.py`; los efectos, en `game/skill_effects.py`. El jefe recibe el daño pero no se aturde ni se empuja.

Una partida guardada de antes de las habilidades, al continuar, muestra una sola pantalla de bienvenida: "El sereno recuerda sus batallas". Recibe una habilidad por jefe vencido (contados desde el punto de guardado) hasta llenar los espacios; los jefes que sobran y las subidas que le tocaban por su nivel de jugador se vuelven niveles de habilidad.

## Controles

- **Menú:** clic o flechas + Enter (Jugar / Tienda / Repetir tutorial / Idioma), `T` abre la tienda y `L` cambia el idioma (se guarda; la primera vez se toma el del navegador o el del sistema).
- **Partida:** flechas para moverse; las armas disparan solas. `Q`, `W` y `E` usan las habilidades (cuando terminan de recargar). `Esc` o `P` pausa. Desde la pausa: **Mejoras (N)**, **Tienda**, volumen y volver al menú (guardando las monedas juntadas).
- **Mejoras pendientes:** subir de nivel, vencer un jefe y la subida de habilidad no cortan la partida: quedan pendientes (el HUD muestra `+N` junto a las monedas) y se eligen desde la pausa, de a una, con clic, `1`/`2`/`3` o flechas + Enter. `Esc` vuelve a la pausa sin perder las que faltan. Se conservan al caer, al reiniciar y al guardar y continuar otro día (van en el progreso guardado).
- **Caíste:** las monedas se depositan y, después de `RESTART_DELAY` segundos (`game/config.py`), la partida sigue sola desde el último punto de guardado, como **Continuar**. Durante la cuenta, `Esc` va al menú, `R` o Enter sigue ya y `T` abre la tienda.
- **Tutorial:** la primera vez que pasa cada cosa (empezar, un enemigo cerca, la primera gema, subir de nivel, la primera moneda) aparece un cartel que la señala y frena la partida. Enter o Espacio siguen; los que piden algo ("Poné pausa con Esc") siguen solos al hacerlo. `S` saltea todo el tutorial. Lo visto se guarda en el perfil y **Repetir tutorial** del menú lo vuelve a mostrar desde el principio. Los pasos están en `game/tutorial_defs.py`.
- **Tienda:** clic, `1`-`4` o flechas + Enter para comprar; `T` o `Esc` vuelve al menú. Abierta desde la pausa, primero deposita las monedas juntadas en la partida, lo comprado se nota ya en la partida actual y al salir se vuelve a la pausa.

## Requisitos

Python 3.11+ (probado con 3.13).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # juego + ruff, mypy y playwright
python -m playwright install chromium # solo para el smoke test web
```

## Comandos

| Qué | Comando |
|-----|---------|
| Jugar en desktop | `python main.py` |
| Tests (headless, sin ventana) | `pytest` |
| Lint | `ruff check .` (con `--fix` arregla lo automático) |
| Formato | `ruff format .` (en CI: `ruff format --check .`) |
| Tipos | `mypy` |
| Build web + servidor local | `pygbag .` → abrir http://localhost:8000 |
| Solo build web (sin servidor) | `pygbag --build .` → queda en `build/web/` |
| Costo de dibujado (300 enemigos) | `python scripts/bench_render.py` (`--full` mide también la lógica) |
| Smoke test en navegador | `python scripts/web_smoke.py` (buildea, abre Chromium headless y falla si el juego no arranca; `--no-build` usa el `build/web` existente, `--screenshot x.png` guarda una captura, `--url <url>` prueba el juego ya publicado) |

`pygbag.ini` excluye del build web todo lo que no es del juego (`.venv`, `tests`, `scripts`, etc.).

## Deploy

Cada push corre `pytest`, los chequeos de calidad (`ruff check`, `ruff format --check`, `mypy`) y el smoke test web: buildea con pygbag, abre el juego en Chromium headless y falla si aparece un `Traceback` en la terminal de pygbag o el canvas queda en 1x1 (la captura queda como artefacto del job). Si todo pasa, cada push a cualquier rama publica ese mismo `build/web` en **Cloudflare Pages** (job `deploy-cloudflare` de `.github/workflows/deploy.yml`) y corre el smoke test contra la URL publicada: `main` va a producción (https://rpg-survival-game.pages.dev) y las demás ramas a un preview en `https://<rama>.rpg-survival-game.pages.dev`. Las URLs quedan en el resumen del run de Actions. Necesita los secrets `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID`. Los PRs no se publican.

El smoke test necesita internet: el `index.html` de pygbag baja su runtime de un CDN.

La configuración de ruff, mypy y pytest está en `pyproject.toml`.

## Simulación de dificultad

Un bot juega solo, sin pantalla, para medir la dificultad de forma reproducible (semillas `0..N-1` y dt fijo: misma corrida, mismo resultado):

```bash
python scripts/simulate.py --profile habil --seeds 10
python scripts/simulate.py --profile quieto --seeds 10 --max-level 6
python scripts/simulate.py --profile habil --seeds 10 --jobs 5  # en paralelo
```

- `quieto`: no se mueve. `habil`: se aleja de los enemigos cercanos y de los bordes, y junta gemas cuando no hay peligro.
- Imprime por semilla el **nivel de juego alcanzado** (y tiempo, nivel de jugador y kills), la mediana, y si se cumplen los objetivos. La partida termina al morir, al llegar a `--max-level` (por defecto, el nivel que el bot hábil nunca debería alcanzar) o al tope de seguridad `--minutes`.
- Los objetivos, la prioridad de mejoras del bot y sus parámetros están en `game/sim_defs.py`.
- Una corrida completa del bot hábil tarda ~1 min por semilla; en `pytest` solo corre un test corto de determinismo.

## Estructura

```
main.py          punto de entrada (loop asíncrono, requerido por pygbag)
game/
  config.py      constantes y valores de balance
  state.py       lógica pura: GameState.update(dt), testeable sin pantalla
  game_level.py  nivel de juego (cuota de kills, jefes); waves.py + wave_defs.py oleadas y escalado
  menu.py        pantallas (menú, partida, game over, tienda) y menús de opciones
  controls.py    eventos de teclado/mouse → acciones según la pantalla
  render.py      dibujado: Renderer.draw(screen, state) (+ render_hud/menus/shop/skills)
  skills.py      habilidades equipadas (Q/E) y recarga; skill_defs.py datos, skill_effects.py efectos,
                 skill_reward.py recompensa al vencer un jefe
  palette.py     todos los colores (ver docs/estetica.md)
  art_*.py       dibujos procedurales; sprites.py los cachea, scene.py calcula tiles y luz
  app.py         loop principal async
  bot.py         bots para medir la dificultad (simulation.py corre partidas, sim_defs.py objetivos)
assets/          imágenes, sonidos
docs/            capturas para este README y guía de estética (fuera del build web)
tests/           pytest (SDL_VIDEODRIVER=dummy)
```
