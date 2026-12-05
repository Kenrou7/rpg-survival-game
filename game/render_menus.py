"""Dibujado de menú de inicio, pausa y Game over. No modifica el estado."""

import math
from dataclasses import dataclass

import pygame

from game import palette as pal
from game.audio_settings import AudioSettings
from game.i18n import t
from game.menu import ConfirmOption, MenuOption, PauseOption, Selection
from game.numbers import compact
from game.render_hud import format_time
from game.state import GameState
from game.ui import menu_button_rects

BUTTON_PADDING = 20  # px libres a los costados del texto de un botón
CONFIRM_LABELS = {ConfirmOption.CANCEL: "confirm.cancel", ConfirmOption.CONFIRM: "confirm.confirm"}
CONFIRM_TEXT = ("confirm.erased", "confirm.kept")  # claves de game/i18n


@dataclass(frozen=True)
class Fonts:
    small: pygame.font.Font
    mid: pygame.font.Font
    big: pygame.font.Font


def menu_labels(state: GameState) -> dict[MenuOption, str]:
    """Con progreso guardado: "Continuar (nivel de juego 11 · jugador 34)" y "Partida nueva"."""
    progress = state.profile.progress
    player_level = 1 if progress is None else progress.player_level
    return {
        MenuOption.CONTINUE: t(
            "menu.continue", game_level=state.continue_level, player_level=player_level
        ),
        MenuOption.PLAY: _play_label(state),
        MenuOption.SHOP: t("menu.shop"),
        MenuOption.TUTORIAL: t("menu.tutorial"),
        MenuOption.LANGUAGE: t("menu.language", name=t("language.name")),
    }


def volume_label(audio: AudioSettings) -> str:
    """ "Música: 60 %", o "Música: silencio (M)" si está silenciada."""
    return t("music.muted") if audio.muted else t("music.volume", percent=round(audio.volume * 100))


def pause_labels(state: GameState) -> dict[PauseOption, str]:
    return {
        PauseOption.RESUME: t("pause.resume"),
        PauseOption.UPGRADES: t("pause.upgrades", count=state.pending_count),
        PauseOption.SHOP: t("pause.shop"),
        PauseOption.VOLUME: volume_label(state.profile.audio),
        PauseOption.MENU: t("pause.menu"),
    }


def _play_label(state: GameState) -> str:
    label = t("menu.new_game") if state.has_progress else t("menu.play")
    if state.debug.active:  # nivel de inicio elegido con las flechas
        label += t("menu.start_level", level=state.debug.start_level)
    return label


def summary_lines(state: GameState) -> list[str]:
    s = state.summary()
    return [
        t("summary.time", time=format_time(s["time"])),
        t("summary.game_level", level=s["game_level"]),
        t("summary.player_level", level=s["level"]),
        t("summary.kills", kills=s["kills"]),
        t("summary.coins", coins=s["coins"], total=compact(state.total_coins)),
    ]


def _blit_center(screen: pygame.Surface, surf: pygame.Surface, center: tuple[int, int]) -> None:
    screen.blit(surf, surf.get_rect(center=center))


def _text(font: pygame.font.Font, text: str) -> pygame.Surface:
    return font.render(text, True, pal.TEXT)


def draw_panel(
    screen: pygame.Surface, rect: pygame.Rect, selected: bool, bg: pal.Color = pal.PANEL
) -> None:
    """Panel de piedra (botón, carta de mejora, fila de tienda); borde ámbar si está elegido."""
    pygame.draw.rect(screen, bg, rect, border_radius=10)
    edge, width = (pal.ACCENT, 3) if selected else (pal.PANEL_EDGE, 1)
    pygame.draw.rect(screen, edge, rect, width, border_radius=10)


def _draw_buttons(
    screen: pygame.Surface, menu: Selection, labels: dict, fonts: Fonts
) -> pygame.Rect:
    """Dibuja los botones del menú y devuelve el rectángulo que los contiene.

    Un texto que no entra en el botón ("Continuar (nivel de juego 11 · jugador 34)")
    va con la fuente chica.
    """
    w, h = screen.get_size()
    rects = menu_button_rects(w, h, len(menu.items))
    for i, (option, rect) in enumerate(zip(menu.items, rects, strict=True)):
        draw_panel(screen, rect, i == menu.selected)
        label = _text(fonts.mid, labels[option])
        if label.get_width() > rect.width - BUTTON_PADDING:
            label = _text(fonts.small, labels[option])
        _blit_center(screen, label, rect.center)
    return rects[0].unionall(rects[1:])


def draw_main_menu(
    screen: pygame.Surface, state: GameState, fonts: Fonts, hero: pygame.Surface
) -> None:
    """Menú de inicio: el sereno, el título, las monedas y los botones."""
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.main_menu, menu_labels(state), fonts)
    title = fonts.big.render(t("game.title"), True, pal.ACCENT)
    title_y = buttons.top - 135
    _blit_center(screen, title, (cx, title_y))
    _blit_center(screen, hero, (cx, title_y - title.get_height() // 2 - hero.get_height() // 2))
    subtitle = fonts.small.render(t("game.subtitle"), True, pal.TEXT_DIM)
    _blit_center(screen, subtitle, (cx, title_y + 50))
    coins = fonts.small.render(t("menu.coins", coins=compact(state.total_coins)), True, pal.GOLD)
    _blit_center(screen, coins, (cx, buttons.top - 30))
    _blit_center(screen, _text(fonts.small, t("menu.hint")), (cx, buttons.bottom + 40))
    _blit_center(screen, _text(fonts.small, t("game.controls")), (cx, buttons.bottom + 80))


def draw_pause(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    cx = screen.get_width() // 2
    buttons = _draw_buttons(screen, state.pause_menu, pause_labels(state), fonts)
    _blit_center(
        screen, fonts.big.render(t("pause.title"), True, pal.ACCENT), (cx, buttons.top - 80)
    )
    _blit_center(screen, _text(fonts.small, t("pause.hint")), (cx, buttons.bottom + 40))
    _blit_center(screen, _text(fonts.small, t("game.controls")), (cx, buttons.bottom + 80))


def countdown_text(state: GameState) -> str:
    """ "Reiniciando en 3…": segundos enteros que faltan, sin bajar de 1."""
    return t("game_over.countdown", seconds=max(1, math.ceil(state.restart_timer)))


def draw_game_over(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    """ "Caíste": resumen y cuenta hasta reiniciar solo desde el punto de guardado."""
    cx, cy = screen.get_rect().center
    _blit_center(screen, fonts.big.render(t("game_over.title"), True, pal.ACCENT), (cx, cy - 190))
    _blit_center(screen, _text(fonts.mid, countdown_text(state)), (cx, cy - 130))
    y = cy - 70
    for line in summary_lines(state):
        _blit_center(screen, _text(fonts.mid, line), (cx, y))
        y += 44
    _blit_center(screen, _text(fonts.small, t("game_over.hint")), (cx, y + 30))


def draw_confirm_new(screen: pygame.Surface, state: GameState, fonts: Fonts) -> None:
    """ "¿Partida nueva?": avisa qué se borra y qué no."""
    cx = screen.get_width() // 2
    labels = {option: t(key) for option, key in CONFIRM_LABELS.items()}
    buttons = _draw_buttons(screen, state.confirm_menu, labels, fonts)
    title = fonts.big.render(t("confirm.title"), True, pal.ACCENT)
    _blit_center(screen, title, (cx, buttons.top - 150))
    for i, key in enumerate(CONFIRM_TEXT):
        _blit_center(screen, _text(fonts.small, t(key)), (cx, buttons.top - 80 + i * 30))
