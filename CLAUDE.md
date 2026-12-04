# RPG survival game

Survivors-like en Python con Pygame, publicado en Cloudflare Pages con pygbag. Lo desarrolla un agente con Kanbot en modo `prod-qa`.

- Board: `RPG survival game` · https://trello.com/b/ca3F2HHW/rpg-survival-game
- Configuración del agente: `.agent/config.toml`.
- Ramas: `main` es producción (https://rpg-survival-game.pages.dev) y `dev` es integración (https://dev.rpg-survival-game.pages.dev). Cada carta va en `card/NN-slug` con PR a `dev` y su preview en Cloudflare (`kanbot preview`).
- Dani aprueba cada carta al moverla a Tested. El despachador la mergea a `dev` en la próxima tanda de QA y crea su carta en el board de QA (https://trello.com/b/IiFEHBql), con la sección `## Para QA` del PR. Con toda la tanda aprobada, el release `dev` → `main` sale solo con el CI en verde (`approval = "auto"`).

Las reglas del modo `prod-qa` de Kanbot te las inyecta el despachador en el system prompt.

---

## Particularidades de este proyecto

- **Dependencias entre cartas:** las cartas de To do tienen una línea `**Depende de:** NN, NN`. Una dependencia está cumplida si esa carta está en To test, Testing o Done.
- **Comentarios viejos:** hasta la migración al kit, el agente comentaba desde la cuenta de Dani firmando con `🤖`. Esos comentarios son del agente, no de Dani.
- **Trello:** solo por `kanbot trello`. `wip/t.py` y el MCP de Trello ya no se usan: publicarían con la cuenta de Dani.
- **Cobertura (modo ocioso):** `pytest --cov=game --cov-report=term-missing`. `test_update_with_max_enemies_is_fast` es sensible a la carga de la máquina y a `--cov`: deseleccionalo localmente; CI lo corre.
- **Navegador:** `python scripts/web_smoke.py` es el smoke test con Playwright.
- **Lint y tipos:** `python -m ruff check .` y `python -m mypy` (sin argumentos: usa la config de `pyproject.toml`, incluye tests/).

## Stack y convenciones

- Python 3.11+, pygame-ce, pygbag para web, pytest.
- Loop principal **asíncrono** (`async def main()` + `await asyncio.sleep(0)` por frame); si no, pygbag no corre en el navegador.
- Valores de balance (daño, velocidades, costos, oleadas) en archivos de datos/config, nunca hardcodeados en la lógica.
- Fail-fast: no tragar excepciones; solo se tolera un guardado corrupto (se recrea y se loguea).
- Rendimiento: pensar siempre en el navegador. Límite de entidades vivas y nada de trabajo pesado por frame.
- Definiciones de enemigos, armas, mejoras, oleadas y guardado con `dataclass`, validadas al cargar.
