"""Menú de inicio, pausa, flujo entre pantallas y HUD (carta 11)."""

import asyncio

import pygame
import pytest

from game import config
from game.app import run
from game.controls import handle_event
from game.game_level import GameLevel
from game.menu import MenuOption, PauseOption, Screen, Selection
from game.render_hud import hud_texts
from game.save import MemoryStorage, SaveData, SaveStore, dump
from game.state import GameState
from game.ui import main_menu_rects, menu_button_rects

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


def button_center(index: int, n: int = 4) -> tuple[int, int]:  # Jugar, Tienda, Historia, Idioma
    return main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, n)[index].center


def pause_button_center(index: int) -> tuple[int, int]:
    n = len(PauseOption)
    return menu_button_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, n)[index].center


def menu_state(storage: MemoryStorage | None = None) -> GameState:
    s = GameState(seed=0, store=SaveStore(storage or MemoryStorage()))
    s.show_menu()
    return s


def die(s: GameState) -> None:
    s.player.hp = 0
    s.update(DT)
    assert s.screen is Screen.GAME_OVER


# --- Menú de inicio ------------------------------------------------------------


@pytest.mark.parametrize(("intro_seen", "screen"), [(True, Screen.MENU), (False, Screen.INTRO)])
def test_game_opens_in_intro_or_menu_and_world_does_not_advance(monkeypatch, intro_seen, screen):
    storage = MemoryStorage(dump(SaveData(intro_seen=intro_seen)))
    monkeypatch.setattr("game.app.default_store", lambda: SaveStore(storage))
    state = asyncio.run(run(max_frames=30))
    assert state.screen is screen
    assert state.elapsed == 0
    assert state.enemies == []


def test_menu_enter_starts_a_fresh_run():
    s = menu_state()
    s.elapsed, s.kills = 50.0, 7  # restos de una partida anterior
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.PLAYING
    assert (s.elapsed, s.kills) == (0, 0)
    s.update(DT)
    assert s.elapsed > 0


def test_menu_arrows_and_enter_open_shop():
    s = menu_state()
    handle_event(s, key(pygame.K_DOWN))
    assert s.main_menu.current is MenuOption.SHOP
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.SHOP


def test_menu_t_opens_shop():
    s = menu_state()
    handle_event(s, key(pygame.K_t))
    assert s.screen is Screen.SHOP


def test_menu_mouse_hover_selects_and_click_activates():
    s = menu_state()
    shop_button = button_center(1)
    handle_event(s, pygame.event.Event(pygame.MOUSEMOTION, pos=shop_button))
    assert s.main_menu.current is MenuOption.SHOP and s.screen is Screen.MENU
    handle_event(s, click(button_center(0)))
    assert s.screen is Screen.PLAYING


def test_menu_click_outside_buttons_does_nothing():
    s = menu_state()
    handle_event(s, click((5, 5)))
    assert s.screen is Screen.MENU and s.main_menu.selected == 0


def test_shop_back_returns_to_menu_with_first_option_selected():
    s = menu_state()
    handle_event(s, key(pygame.K_DOWN))
    handle_event(s, key(pygame.K_RETURN))
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU
    assert s.main_menu.current is MenuOption.PLAY


# --- Pausa ---------------------------------------------------------------------


@pytest.mark.parametrize("pause_key", [pygame.K_ESCAPE, pygame.K_p])
def test_pause_freezes_and_resumes(pause_key: int):
    s = GameState(seed=0)
    s.update(DT, (1, 0))
    handle_event(s, key(pause_key))
    assert s.paused
    frozen = (s.elapsed, s.player.x, len(s.enemies), s.spawner.timer)
    for _ in range(120):
        s.update(DT, (1, 0))
    assert (s.elapsed, s.player.x, len(s.enemies), s.spawner.timer) == frozen
    handle_event(s, key(pause_key))
    assert not s.paused
    s.update(DT, (1, 0))
    assert s.elapsed > frozen[0] and s.player.x > frozen[1]


def test_pause_ignored_while_choosing_upgrade():
    s = GameState(seed=0)
    s.experience.add(s.experience.needed)
    s.update(DT)
    assert s.choosing
    handle_event(s, key(pygame.K_ESCAPE))
    assert not s.paused and s.choosing


def test_pause_menu_resume_by_click():
    s = GameState(seed=0)
    handle_event(s, key(pygame.K_p))
    handle_event(s, click(pause_button_center(0)))
    assert not s.paused and s.screen is Screen.PLAYING


def test_pause_menu_back_to_menu_banks_run_coins():
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    s.run_coins = 12
    handle_event(s, key(pygame.K_ESCAPE))
    handle_event(s, key(pygame.K_UP))  # da la vuelta: la última opción
    assert s.pause_menu.current is PauseOption.MENU
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.MENU and not s.paused
    assert s.total_coins == 12
    assert GameState(seed=0, store=SaveStore(storage)).total_coins == 12
    s.abandon_run()  # fuera de la partida no vuelve a sumar
    assert s.total_coins == 12


def test_pause_menu_reopens_on_continue():
    s = GameState(seed=0)
    s.toggle_pause()
    s.pause_menu.move_selection(1)
    s.toggle_pause()
    s.toggle_pause()
    assert s.pause_menu.current is PauseOption.RESUME


def test_pause_only_while_playing():
    s = menu_state()
    s.toggle_pause()
    assert not s.paused


def test_restart_unpauses():
    s = GameState(seed=0)
    s.toggle_pause()
    s.restart()
    assert not s.paused


# --- Game over y flujo completo --------------------------------------------------


def test_game_over_escape_goes_to_menu():
    s = GameState(seed=0)
    die(s)
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU


def test_game_over_m_mutes_instead_of_going_to_menu():
    s = GameState(seed=0)
    die(s)
    handle_event(s, key(pygame.K_m))
    assert s.screen is Screen.GAME_OVER and s.profile.audio.muted


def test_full_flow_menu_run_game_over_shop_menu():
    storage = MemoryStorage()
    s = menu_state(storage)
    handle_event(s, key(pygame.K_RETURN))  # Jugar
    s.update(DT)
    s.run_coins = 40
    die(s)
    assert s.total_coins == 40
    handle_event(s, key(pygame.K_t))  # Tienda
    assert s.screen is Screen.SHOP
    handle_event(s, key(pygame.K_1))
    assert s.total_coins < 40
    handle_event(s, key(pygame.K_ESCAPE))  # Menú
    assert s.screen is Screen.MENU
    handle_event(s, key(pygame.K_RETURN))  # Jugar otra vez, con la mejora
    assert s.screen is Screen.PLAYING and s.run_coins == 0


def test_render_every_screen_does_not_crash():
    from game.render import Renderer

    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        r = Renderer()
        s = menu_state()
        r.draw(screen, s)
        s.restart()
        s.update(DT)
        r.draw(screen, s)
        s.toggle_pause()
        r.draw(screen, s)
        s.toggle_pause()
        die(s)
        r.draw(screen, s)
        s.open_shop()
        r.draw(screen, s)
    finally:
        pygame.quit()


# --- HUD -----------------------------------------------------------------------


def test_hud_shows_the_four_values_and_follows_state():
    s = GameState(seed=0)
    before = hud_texts(s)
    assert before == {
        "hp": f"{config.PLAYER_MAX_HP}/{config.PLAYER_MAX_HP}",
        "level": "Nivel de jugador 1",
        "game_level": "Nivel de juego 1",
        "time": "00:00",
        "coins": "0",
    }
    s.player.hp -= 10
    s.run_coins = 3
    s.experience.add(s.experience.needed)
    s.elapsed = 65.0
    s.update(DT)
    after = hud_texts(s)
    assert after["hp"].startswith(f"{s.player.hp}/")
    assert after["level"] == f"Nivel de jugador {s.experience.level}" != before["level"]
    assert after["game_level"] == "Nivel de juego 1"  # subir de nivel de jugador no lo mueve
    assert after["time"] == "01:05"
    assert after["coins"] == str(s.run_coins)


# --- Selection -----------------------------------------------------------------


def test_selection_wraps_and_rejects_empty():
    sel = Selection(["a", "b", "c"])
    sel.move_selection(-1)
    assert sel.current == "c"
    sel.move_selection(2)
    assert sel.current == "b"
    sel.reset()
    assert sel.current == "a"
    with pytest.raises(ValueError):
        Selection([])


def test_hud_shows_game_level_apart_from_player_level():
    s = GameState(seed=0)
    s.game_level = GameLevel(7)
    texts = hud_texts(s)
    assert texts["game_level"] == "Nivel de juego 7"
    assert texts["level"] == "Nivel de jugador 1"
    s.game_level = GameLevel(10)
    assert hud_texts(s)["game_level"] == "Nivel de juego 10 · Jefe"
    s.game_level = GameLevel(100)
    assert hud_texts(s)["game_level"] == "Nivel de juego 100 · Mega jefe"
