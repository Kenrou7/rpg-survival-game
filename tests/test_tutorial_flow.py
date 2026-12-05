"""Tutorial en la partida: frena el juego, teclas, acciones del jugador y menú (carta 52)."""

import json

import pygame
import pytest

from game.controls import handle_event
from game.loot import Coin
from game.menu import MenuOption, PauseOption, Screen
from game.save import MemoryStorage, SaveStore
from game.spawner import build_enemy
from game.state import GameState
from game.tutorial import TutorialProgress
from game.tutorial_defs import ENEMY_NEAR_DISTANCE
from game.xp import Gem

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def state(storage: MemoryStorage | None = None) -> GameState:
    s = GameState(seed=0, store=SaveStore(storage or MemoryStorage()), tutorial=True)
    s.enemies = []
    return s


def past_intro(storage: MemoryStorage | None = None) -> GameState:
    """Ya vio "Este sos vos": la partida corre hasta el próximo evento."""
    s = state(storage)
    handle_event(s, key(pygame.K_RETURN))
    assert s.tutorial_step is None
    return s


def step_id(s: GameState) -> str | None:
    step = s.tutorial_step
    return None if step is None else step.id


def saved(storage: MemoryStorage) -> dict:
    assert storage.text is not None
    return json.loads(storage.text)["tutorial"]


def select(s: GameState, option: PauseOption) -> None:
    s.pause_menu.select(s.pause_menu.items.index(option))
    handle_event(s, key(pygame.K_RETURN))


def test_the_run_starts_with_the_first_card_and_is_frozen():
    s = state()
    s.enemies = [build_enemy("basic", s.player.x + 500, s.player.y)]
    assert step_id(s) == "you" and not s.in_play
    x = s.enemies[0].x
    for _ in range(30):
        s.update(DT, (1, 0))
    assert s.elapsed == 0 and s.enemies[0].x == x


@pytest.mark.parametrize("k", [pygame.K_RETURN, pygame.K_SPACE])
def test_enter_or_space_go_on_and_the_run_moves(k):
    storage = MemoryStorage()
    s = state(storage)
    handle_event(s, key(k))
    assert s.tutorial_step is None and s.in_play
    s.update(DT)
    assert s.elapsed > 0
    assert saved(storage)["seen"] == ["you"]


def test_escape_is_not_skip_and_does_not_pause_over_a_card():
    s = state()
    handle_event(s, key(pygame.K_ESCAPE))
    assert step_id(s) == "you" and not s.paused


def test_s_skips_everything_and_it_stays_skipped():
    storage = MemoryStorage()
    s = state(storage)
    handle_event(s, key(pygame.K_s))
    assert s.tutorial_step is None and saved(storage)["skipped"] is True
    again = state(storage)
    assert again.tutorial_step is None and again.tutorial.finished


def test_seen_steps_do_not_come_back_in_a_new_session():
    storage = MemoryStorage()
    past_intro(storage)
    assert state(storage).tutorial_step is None


def test_first_enemy_close_by():
    s = past_intro()
    p = s.player
    s.enemies = [build_enemy("basic", p.x + ENEMY_NEAR_DISTANCE * 2, p.y)]
    s.update(DT)
    assert s.tutorial_step is None
    s.enemies[0].x = p.x + ENEMY_NEAR_DISTANCE / 2
    s.update(DT)
    assert step_id(s) == "enemy"


def test_gem_then_bar_then_level():
    s = past_intro()
    s._drop([Gem(s.player.x + 200, s.player.y, 1, 6)], [])
    assert step_id(s) == "gem"
    handle_event(s, key(pygame.K_RETURN))
    s.gems = [Gem(s.player.x, s.player.y, 1, 6)]
    s.update(DT)
    assert step_id(s) == "xp_bar"
    handle_event(s, key(pygame.K_RETURN))
    assert step_id(s) == "level"


def test_level_up_walks_through_pause_upgrades_and_choice():
    storage = MemoryStorage()
    s = past_intro(storage)
    s.experience.add(s.experience.needed)
    assert step_id(s) == "level_up"
    handle_event(s, key(pygame.K_RETURN))  # pide una acción: Enter no la cierra
    assert step_id(s) == "level_up"
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.paused and step_id(s) == "open_upgrades"
    select(s, PauseOption.UPGRADES)
    assert s.choosing and step_id(s) == "choose_upgrade"
    handle_event(s, key(pygame.K_1))
    assert s.tutorial_step is None and s.pending_count == 0
    assert saved(storage)["seen"][-3:] == ["level_up", "open_upgrades", "choose_upgrade"]


def test_coin_walks_to_the_shop_and_enter_there_does_not_buy():
    s = past_intro()
    s._drop([], [Coin(s.player.x + 200, s.player.y, 1, 7)])
    assert step_id(s) == "coin"
    handle_event(s, key(pygame.K_RETURN))
    assert step_id(s) == "coin_pause"
    handle_event(s, key(pygame.K_ESCAPE))
    assert step_id(s) == "open_shop"
    s.profile.coins = 1000
    select(s, PauseOption.SHOP)
    assert s.screen is Screen.SHOP and step_id(s) == "shop"
    handle_event(s, key(pygame.K_RETURN))
    assert s.tutorial_step is None and s.profile.coins == 1000 and s.screen is Screen.SHOP


def test_no_card_over_the_welcome_screen():
    s = state()
    s.welcome_bosses = 1
    assert s.tutorial_step is None
    handle_event(s, key(pygame.K_RETURN))  # cierra la bienvenida, no el cartel
    assert not s.welcoming and step_id(s) == "you"


def test_menu_option_replays_the_tutorial_from_the_start():
    storage = MemoryStorage()
    s = state(storage)
    handle_event(s, key(pygame.K_s))
    s.show_menu()
    s.main_menu.select(s.main_menu.items.index(MenuOption.TUTORIAL))
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.PLAYING and step_id(s) == "you"
    assert saved(storage) == {"seen": [], "skipped": False}


def test_replay_keeps_the_saved_run():
    storage = MemoryStorage()
    s = state(storage)
    s.profile.tutorial = TutorialProgress(skipped=True)
    s.experience.add(s.experience.needed)
    s.abandon_run()  # guarda el progreso
    assert s.has_progress
    s.replay_tutorial()
    assert s.experience.level == 2 and step_id(s) == "you"


def test_tests_of_other_systems_have_no_tutorial():
    assert GameState(seed=0).tutorial_step is None
