"""Dibujado del cartel del tutorial: texto, resaltado y flecha a lo que señala.

`target_rect` y `panel_rect` son puros (sin dibujar) para testear dónde cae
cada cosa. No modifica el estado.
"""

import math
from collections.abc import Iterable, Sequence

import pygame

from game import config
from game import palette as pal
from game.i18n import t
from game.menu import PauseOption
from game.render_hud import hud_texts
from game.render_menus import draw_panel, pause_labels
from game.state import GameState
from game.tutorial import Positioned
from game.tutorial_defs import Target, TutorialStep
from game.ui import menu_button_rects

PANEL_W = 760  # cartel abajo o arriba de la pantalla
SIDE_PANEL_W = 360  # cartel al costado de la pausa: el centro lo ocupan los botones
PANEL_PAD = 18
PANEL_MARGIN = 24  # px al borde de la pantalla
TOP_PANEL_Y = 70  # debajo de la barra de vida, las monedas y las habilidades
LINE_GAP = 4
RING_PAD = 10  # px de aire entre lo señalado y su resaltado
ENTITY_RING = 22  # medio lado del resaltado de un enemigo, gema o moneda
ARROW_HEAD = 14
HUD_MARGIN = 12  # como en render_hud: el nivel va arriba a la derecha
HUD_LEVEL_Y = 14
XP_BAR_H = 8

_PAUSE_TARGETS = {
    Target.UPGRADES_OPTION: PauseOption.UPGRADES,
    Target.SHOP_OPTION: PauseOption.SHOP,
}


def step_text(state: GameState, step: TutorialStep) -> str:
    """El texto del cartel, con el nombre real del botón de la pausa que señala."""
    option = _PAUSE_TARGETS.get(step.target)
    return t(step.text, option=pause_labels(state)[option] if option else "")


def hint_text(step: TutorialStep) -> str:
    """Cómo seguir: los pasos que piden una acción no se cierran con Enter."""
    return t("tutorial.hint_action" if step.action else "tutorial.hint")


def _nearest(state: GameState, things: Iterable[Positioned]) -> pygame.Rect | None:
    p = state.player
    best = min(things, key=lambda o: (o.x - p.x) ** 2 + (o.y - p.y) ** 2, default=None)
    if best is None:
        return None
    x, y = state.camera.world_to_screen(best.x, best.y)
    return pygame.Rect(0, 0, 2 * ENTITY_RING, 2 * ENTITY_RING).move(
        round(x) - ENTITY_RING, round(y) - ENTITY_RING
    )


def _entities(state: GameState, target: Target) -> Iterable[Positioned] | None:
    """Lo que hay en el mundo para un objetivo que es una cosa del mapa (None si no lo es)."""
    entities: dict[Target, Iterable[Positioned]] = {
        Target.PLAYER: (state.player,),
        Target.ENEMY: state.enemies,
        Target.GEM: state.gems,
        Target.COIN: state.coins,
    }
    return entities.get(target)


def target_rect(
    state: GameState, target: Target, font: pygame.font.Font, size: tuple[int, int]
) -> pygame.Rect | None:
    """Dónde está en pantalla lo que señala el cartel; None si no hay nada que señalar."""
    w, h = size
    things = _entities(state, target)
    if things is not None:
        return _nearest(state, things)
    if target is Target.XP_BAR:
        return pygame.Rect(0, 0, w, XP_BAR_H)
    if target is Target.PLAYER_LEVEL:
        tw, th = font.size(hud_texts(state)["level"])
        return pygame.Rect(w - HUD_MARGIN - tw, HUD_LEVEL_Y, tw, th)
    option = _PAUSE_TARGETS.get(target)
    if option is None or option not in state.pause_menu.items:
        return None
    rects = menu_button_rects(w, h, len(state.pause_menu.items))
    return rects[state.pause_menu.items.index(option)]


def panel_rect(target: pygame.Rect | None, height: int, size: tuple[int, int]) -> pygame.Rect:
    """Abajo por defecto; arriba si lo señalado está abajo; al costado si es un botón."""
    w, h = size
    if target is not None and target.width == config.MENU_BUTTON_W:
        rect = pygame.Rect(0, 0, SIDE_PANEL_W, height)
        rect.midleft = (target.right + PANEL_MARGIN * 2, target.centery)
        return rect.clamp(pygame.Rect(0, 0, w, h).inflate(-2 * PANEL_MARGIN, 0))
    rect = pygame.Rect(0, 0, PANEL_W, height)
    if target is not None and target.centery > h // 2:
        rect.midtop = (w // 2, TOP_PANEL_Y)
    else:
        rect.midbottom = (w // 2, h - PANEL_MARGIN)
    return rect


def wrap(font: pygame.font.Font, text: str, width: int) -> list[str]:
    """Corta el texto en renglones que entran en `width` px (de a palabras)."""
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}" if line else word
        if line and font.size(candidate)[0] > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return [*lines, line] if line else lines


def _render_lines(
    lines: Sequence[str], font: pygame.font.Font, color: pal.Color
) -> list[pygame.Surface]:
    return [font.render(line, True, color) for line in lines]


def draw_tutorial(
    screen: pygame.Surface,
    state: GameState,
    step: TutorialStep,
    fonts: tuple[pygame.font.Font, pygame.font.Font],
) -> None:
    """`fonts` = (texto del cartel, ayuda y HUD)."""
    text_font, small = fonts
    size = screen.get_size()
    target = target_rect(state, step.target, small, size)
    probe = panel_rect(target, 0, size)  # el ancho no depende de la altura
    body = _render_lines(
        wrap(text_font, step_text(state, step), probe.width - 2 * PANEL_PAD), text_font, pal.TEXT
    )
    hint = small.render(hint_text(step), True, pal.TEXT_DIM)
    height = sum(s.get_height() + LINE_GAP for s in body) + hint.get_height() + 3 * PANEL_PAD
    panel = panel_rect(target, height, size)
    if target is not None:
        _draw_highlight(screen, target)
        _draw_arrow(screen, panel, target)
    draw_panel(screen, panel, True)
    y = panel.y + PANEL_PAD
    for surf in body:
        screen.blit(surf, (panel.x + PANEL_PAD, y))
        y += surf.get_height() + LINE_GAP
    screen.blit(
        hint, hint.get_rect(bottomright=(panel.right - PANEL_PAD, panel.bottom - PANEL_PAD))
    )


def _draw_highlight(screen: pygame.Surface, target: pygame.Rect) -> None:
    pygame.draw.rect(screen, pal.ACCENT, target.inflate(RING_PAD, RING_PAD), 3, border_radius=12)


def _draw_arrow(screen: pygame.Surface, panel: pygame.Rect, target: pygame.Rect) -> None:
    """Del borde del cartel al borde del resaltado, con punta."""
    ring = target.inflate(RING_PAD, RING_PAD)
    end = _edge_point(ring, panel.center)
    start = _edge_point(panel, end)
    pygame.draw.line(screen, pal.ACCENT, start, end, 4)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    head = [
        end,
        (end[0] - ARROW_HEAD * math.cos(angle - 0.5), end[1] - ARROW_HEAD * math.sin(angle - 0.5)),
        (end[0] - ARROW_HEAD * math.cos(angle + 0.5), end[1] - ARROW_HEAD * math.sin(angle + 0.5)),
    ]
    pygame.draw.polygon(screen, pal.ACCENT, head)


def _edge_point(rect: pygame.Rect, toward: tuple[float, float]) -> tuple[float, float]:
    """El punto del borde de `rect` en la recta de su centro hacia `toward`."""
    cx, cy = rect.center
    dx, dy = toward[0] - cx, toward[1] - cy
    if dx == 0 and dy == 0:
        return float(cx), float(cy)
    sx = rect.width / 2 / abs(dx) if dx else math.inf
    sy = rect.height / 2 / abs(dy) if dy else math.inf
    s = min(sx, sy, 1.0)
    return cx + dx * s, cy + dy * s
