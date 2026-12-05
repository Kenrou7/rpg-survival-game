"""Intro de la historia (carta 43): avance, fundido, salteo, primera vez y menú."""

import json

import pygame
import pytest

from game import config, i18n
from game.controls import handle_event
from game.i18n import t
from game.intro import INTRO, Intro, IntroDef
from game.menu import MenuOption, Screen
from game.render_intro import wrap_lines
from game.render_menus import menu_labels
from game.save import SAVE_VERSION, MemoryStorage, SaveData, SaveStore, dump, parse
from game.state import GameState
from game.ui import main_menu_rects
from game.validation import DefinitionError

SPEC = IntroDef(frames=("intro.1", "intro.2"), hold=2.0, fade=0.5)  # 3 s por cuadro


def state(storage: MemoryStorage) -> GameState:
    return GameState(seed=0, store=SaveStore(storage))


def fresh_title() -> tuple[GameState, MemoryStorage]:
    storage = MemoryStorage()
    s = state(storage)
    s.show_title()
    return s, storage


def saved(storage: MemoryStorage) -> SaveData:
    return SaveStore(storage).load()


# --- Definición ------------------------------------------------------------------


def test_real_intro_has_four_or_five_frames_with_texts():
    assert 4 <= len(INTRO.frames) <= 5
    for code in i18n.LANGUAGES:
        i18n.set_language(code)
        assert all(t(key).strip() for key in INTRO.frames)
    i18n.set_language("es")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"frames": (), "hold": 1.0, "fade": 0.5},
        {"frames": ("intro.1",), "hold": 0.0, "fade": 0.5},
        {"frames": ("intro.1",), "hold": 1.0, "fade": -1.0},
        {"frames": ("intro.no_existe",), "hold": 1.0, "fade": 0.5},
    ],
)
def test_invalid_intro_fails_on_load(kwargs):
    with pytest.raises(DefinitionError):
        IntroDef(**kwargs)


# --- Avance y fundido ----------------------------------------------------------------


def test_frame_fades_in_holds_and_fades_out():
    intro = Intro(SPEC)
    assert intro.frame == 0 and intro.alpha == 0.0
    intro.tick(0.25)
    assert intro.alpha == pytest.approx(0.5)
    intro.tick(1.0)  # 1.25 s: entero
    assert intro.alpha == 1.0
    intro.tick(1.5)  # 2.75 s: a mitad del fundido de salida
    assert intro.frame == 0 and intro.alpha == pytest.approx(0.5)


def test_frames_advance_one_after_another_and_then_finish():
    intro = Intro(SPEC)
    intro.tick(3.1)
    assert intro.frame == 1 and intro.text_key == "intro.2" and not intro.finished
    intro.tick(2.8)  # 5.9 s de 6
    assert not intro.finished
    intro.tick(0.2)
    assert intro.finished and intro.frame == 1 and intro.alpha == 0.0


def test_skip_finishes_at_once():
    intro = Intro(SPEC)
    intro.tick(0.1)
    intro.skip()
    assert intro.finished and intro.alpha == 0.0


# --- Primera vez y guardado ---------------------------------------------------------


def test_first_launch_shows_intro_and_world_does_not_advance():
    s, _ = fresh_title()
    assert s.screen is Screen.INTRO
    s.update(1.0)
    assert s.elapsed == 0 and s.enemies == []
    assert s.intro.elapsed > 0


def test_intro_ends_alone_goes_to_menu_and_is_remembered():
    s, storage = fresh_title()
    for _ in range(int(INTRO.duration / 0.1) + 5):
        s.update(0.1)
    assert s.screen is Screen.MENU
    assert saved(storage).intro_seen
    again = state(storage)
    again.show_title()
    assert again.screen is Screen.MENU


@pytest.mark.parametrize(
    "event",
    [
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(10, 10), button=1),
    ],
)
def test_any_key_or_click_skips_to_menu_and_saves(event):
    s, storage = fresh_title()
    handle_event(s, event)
    assert s.screen is Screen.MENU
    assert saved(storage).intro_seen


def test_mouse_motion_does_not_skip():
    s, _ = fresh_title()
    handle_event(s, pygame.event.Event(pygame.MOUSEMOTION, pos=(10, 10)))
    assert s.screen is Screen.INTRO


def test_story_option_replays_intro_from_the_start():
    s, storage = fresh_title()
    s.skip_intro()
    assert MenuOption.STORY in s.main_menu.items
    s.main_menu.select(s.main_menu.items.index(MenuOption.STORY))
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert s.screen is Screen.INTRO
    assert s.intro.elapsed == 0 and not s.intro.finished
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert s.screen is Screen.MENU and saved(storage).intro_seen


def test_story_label_in_both_languages():
    s, _ = fresh_title()
    i18n.set_language("es")
    assert menu_labels(s)[MenuOption.STORY] == "Historia"
    i18n.set_language("en")
    assert menu_labels(s)[MenuOption.STORY] == "Story"
    i18n.set_language("es")


def test_save_keeps_intro_seen():
    data = parse(dump(SaveData(intro_seen=True)))
    assert data.intro_seen


def test_v5_save_migrates_without_intro_seen():
    v5 = {"version": 5, "coins": 7, "shop_levels": {}, "language": "en"}
    data = parse(json.dumps(v5))
    assert data.version == SAVE_VERSION and not data.intro_seen
    assert data.coins == 7 and data.language == "en"


def test_corrupt_intro_seen_counts_as_not_seen():
    raw = json.loads(dump(SaveData(coins=3)))
    raw["intro_seen"] = "sí"
    data = parse(json.dumps(raw))
    assert not data.intro_seen and data.coins == 3


# --- Corte de líneas ----------------------------------------------------------------


def measure(text: str) -> int:
    return len(text)


def test_wrap_lines_fits_width():
    lines = wrap_lines("uno dos tres cuatro cinco", 9, measure)
    assert lines == ["uno dos", "tres", "cuatro", "cinco"]
    assert all(len(line) <= 9 for line in lines)


def test_wrap_lines_breaks_on_newline():
    assert wrap_lines("hola\nchau", 100, measure) == ["hola", "chau"]


def test_wrap_lines_long_word_goes_alone():
    assert wrap_lines("a palabrísima b", 4, measure) == ["a", "palabrísima", "b"]


def test_main_menu_with_five_buttons_leaves_room_for_hero_and_hints():
    rects = main_menu_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(MenuOption))
    hero_and_title = 115 + 66 + 120  # sereno del menú, título y su separación
    assert rects[0].top >= hero_and_title - 66 // 2
    assert rects[-1].bottom + 80 + 20 <= config.SCREEN_HEIGHT  # dos líneas de ayuda
