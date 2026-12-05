"""Punto de guardado en cada jefe y progreso del jugador que se conserva (carta 23)."""

import json
import logging

import pygame
import pytest

from game import config
from game.controls import handle_event
from game.game_level import GameLevel
from game.menu import ConfirmOption, MenuOption, Screen
from game.progress import Checkpoint, RunProgress
from game.render_menus import menu_labels
from game.save import SAVE_VERSION, MemoryStorage, SaveData, SaveStore, dump, parse
from game.state import GameState
from game.upgrade_defs import UPGRADE_DEFS
from game.validation import DefinitionError
from game.wave_defs import BOSS_EVERY

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def state(storage: MemoryStorage) -> GameState:
    return GameState(seed=0, store=SaveStore(storage))


def kill_boss(s: GameState, level: int) -> None:
    s.game_level = GameLevel(level)
    s.start_boss_fight()
    assert s.boss is not None
    s.boss.hp = 0
    s._update_combat(0)
    assert s.game_level.level == level + 1


def level_up(s: GameState, times: int) -> None:
    """Sube `times` niveles eligiendo siempre la primera opción."""
    for _ in range(times):
        s.experience.add(s.experience.needed)
        s.upgrades.next_offer()
        s.choose(0)


def die(s: GameState) -> None:
    s.player.hp = 0
    s.update(DT)
    assert s.screen is Screen.GAME_OVER


def test_defeating_a_boss_saves_the_checkpoint():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 20)
    assert s.profile.checkpoint == Checkpoint(20)
    assert s.checkpoint_notice > 0
    reloaded = state(storage)  # recargar la página
    assert reloaded.profile.checkpoint == Checkpoint(20)
    assert reloaded.profile.progress is not None


def test_non_boss_kill_does_not_save_a_checkpoint():
    s = state(MemoryStorage())
    e = s.spawn_enemy("basic")
    assert e is not None
    e.hp = 0
    s._update_combat(0)
    assert s.profile.checkpoint is None


def test_checkpoint_notice_fades():
    s = state(MemoryStorage())
    kill_boss(s, BOSS_EVERY)
    s.enemies = []
    s.update(DT)
    assert not s.choosing and s.skill_reward.pending == 1  # queda pendiente (carta 47)
    for _ in range(round(config.CHECKPOINT_NOTICE_TIME / DT) + 5):
        s.update(DT)
    assert s.checkpoint_notice == 0


def test_dying_after_checkpoint_continues_next_level_with_progress():
    storage = MemoryStorage()
    s = state(storage)
    level_up(s, 6)
    kill_boss(s, 10)
    s.game_level = GameLevel(20)  # muere contra el jefe del 20
    level_up(s, 2)
    levels, player_level, max_hp = dict(s.upgrades.levels), s.experience.level, s.player.max_hp
    s.experience.add(1)
    xp = s.experience.xp
    die(s)

    reloaded = state(storage)
    reloaded.show_menu()
    assert reloaded.main_menu.current is MenuOption.CONTINUE
    assert menu_labels(reloaded)[MenuOption.CONTINUE] == (
        f"Continuar (nivel de juego 11 · jugador {player_level})"
    )
    handle_event(reloaded, key(pygame.K_RETURN))
    assert reloaded.screen is Screen.PLAYING
    assert reloaded.game_level.level == 11
    assert (reloaded.experience.level, reloaded.experience.xp) == (player_level, xp)
    assert reloaded.upgrades.levels == levels
    assert reloaded.player.max_hp == max_hp
    assert reloaded.player.hp == reloaded.player.max_hp
    assert reloaded.enemies == [] and reloaded.boss is None


def test_continue_restores_upgrade_stats():
    storage = MemoryStorage()
    s = state(storage)
    for uid in ("damage", "move_speed"):
        s.upgrades.offer, s.upgrades.pending = [uid], 1
        s.choose(0)
    mods, speed = s.upgrades.mods, s.player.speed
    die(s)
    s.continue_run()
    assert s.upgrades.mods == mods
    assert s.player.speed == speed


def test_pending_choices_are_kept_on_continue():
    storage = MemoryStorage()
    s = state(storage)
    s.experience.add(s.experience.needed)  # sube y muere antes de elegir
    die(s)
    s.continue_run()
    s.update(DT)
    assert s.pending_count >= 1 and not s.choosing
    s.toggle_pause()
    s.open_pending()
    assert s.choosing


def test_without_checkpoint_continue_starts_at_level_one_with_progress():
    storage = MemoryStorage()
    s = state(storage)
    s.game_level = GameLevel(7)
    level_up(s, 3)
    die(s)
    s.continue_run()
    assert s.game_level.level == 1 and s.experience.level == 4


def test_abandon_saves_progress():
    storage = MemoryStorage()
    s = state(storage)
    level_up(s, 2)
    s.abandon_run()
    progress = state(storage).profile.progress
    assert progress is not None and progress.player_level == 3


def test_coins_are_not_banked_twice_when_continuing_and_dying_again():
    storage = MemoryStorage()
    s = state(storage)
    s.run_coins = 10
    kill_boss(s, 10)  # el punto de guardado no deposita
    assert s.total_coins == 0
    die(s)
    assert s.total_coins == 10
    s.continue_run()
    assert s.run_coins == 0
    s.run_coins = 5
    die(s)
    assert s.total_coins == 15
    s.abandon_run()  # ya no está jugando: no vuelve a sumar
    assert state(storage).total_coins == 15


# --- Menú: continuar y partida nueva ------------------------------------------------


def test_menu_without_progress_has_no_continue():
    s = state(MemoryStorage())
    s.show_menu()
    assert s.main_menu.items == [
        MenuOption.PLAY,
        MenuOption.SHOP,
        MenuOption.TUTORIAL,
        MenuOption.LANGUAGE,
    ]
    assert menu_labels(s)[MenuOption.PLAY] == "Jugar"


def test_new_game_asks_confirmation_and_cancel_keeps_progress():
    storage = MemoryStorage()
    s = state(storage)
    kill_boss(s, 10)
    s.show_menu()
    assert s.main_menu.items == [
        MenuOption.CONTINUE,
        MenuOption.PLAY,
        MenuOption.SHOP,
        MenuOption.TUTORIAL,
        MenuOption.LANGUAGE,
    ]
    assert menu_labels(s)[MenuOption.PLAY] == "Partida nueva"
    handle_event(s, key(pygame.K_DOWN))
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.CONFIRM_NEW
    assert s.confirm_menu.current is ConfirmOption.CANCEL
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.MENU
    assert state(storage).profile.checkpoint == Checkpoint(10)


def test_confirm_escape_goes_back_to_menu():
    s = state(MemoryStorage())
    kill_boss(s, 10)
    s.show_menu()
    s.play()
    handle_event(s, key(pygame.K_ESCAPE))
    assert s.screen is Screen.MENU and s.profile.checkpoint is not None


def test_confirmed_new_game_clears_run_but_keeps_coins_and_shop():
    storage = MemoryStorage()
    s = state(storage)
    s.profile.coins = 50
    s.profile.shop_levels = {"damage": 2}
    kill_boss(s, 10)
    s.show_menu()
    s.play()
    handle_event(s, key(pygame.K_DOWN))
    handle_event(s, key(pygame.K_RETURN))
    assert s.screen is Screen.PLAYING and s.game_level.level == 1
    reloaded = state(storage)
    assert reloaded.profile == SaveData(coins=50, shop_levels={"damage": 2})
    assert not reloaded.has_progress


def test_game_over_restart_key_continues():
    s = state(MemoryStorage())
    kill_boss(s, 10)
    level_up(s, 1)
    die(s)
    handle_event(s, key(pygame.K_r))
    assert s.screen is Screen.PLAYING
    assert s.game_level.level == 11 and s.experience.level == 2


# --- Guardado: formato, migración y corruptos ---------------------------------------


def test_v1_save_migrates_keeping_coins_and_shop():
    v1 = json.dumps({"version": 1, "coins": 33, "shop_levels": {"damage": 2, "max_hp": 1}})
    data = SaveStore(MemoryStorage(v1)).load()
    assert data == SaveData(coins=33, shop_levels={"damage": 2, "max_hp": 1})
    assert data.version == SAVE_VERSION == 6
    assert data.checkpoint is None and data.progress is None


def test_roundtrip_keeps_checkpoint_and_progress():
    uid = next(iter(UPGRADE_DEFS))
    data = SaveData(
        coins=4,
        checkpoint=Checkpoint(50),
        progress=RunProgress(player_level=7, xp=3, upgrades={uid: 2}, pending_choices=1),
    )
    assert parse(dump(data)) == data


def _with(**parts: object) -> str:
    return json.dumps({"version": 2, "coins": 9, "shop_levels": {"damage": 1}, **parts})


GOOD_PROGRESS = {"player_level": 3, "xp": 0, "upgrades": {}, "weapons": ["magic_bolt"]}


@pytest.mark.parametrize(
    "parts",
    [
        {"checkpoint": {"boss_level": 0}},
        {"checkpoint": {"boss_level": "diez"}},
        {"checkpoint": {"nivel": 10}},
        {"checkpoint": [10]},
        {"progress": {**GOOD_PROGRESS, "player_level": 0}},
        {"progress": {**GOOD_PROGRESS, "xp": -1}},
        {"progress": {**GOOD_PROGRESS, "xp": 10**9}},
        {"progress": {**GOOD_PROGRESS, "upgrades": {"no_existe": 1}}},
        {"progress": {**GOOD_PROGRESS, "upgrades": {"damage": 1.5}}},
        {"progress": {**GOOD_PROGRESS, "upgrades": []}},
        {"progress": {**GOOD_PROGRESS, "weapons": ["espada"]}},
        {"progress": {**GOOD_PROGRESS, "weapons": [[1]]}},
        {"progress": {**GOOD_PROGRESS, "extra": 1}},
        {"progress": "basura"},
    ],
)
def test_corrupt_checkpoint_or_progress_is_dropped_keeping_profile(parts, caplog):
    with caplog.at_level(logging.WARNING, logger="game.save"):
        data = SaveStore(MemoryStorage(_with(**parts))).load()
    assert (data.coins, data.shop_levels) == (9, {"damage": 1})
    assert data.checkpoint is None and data.progress is None
    assert "corrupto" in caplog.text


def test_corrupt_progress_keeps_valid_checkpoint():
    text = _with(checkpoint={"boss_level": 10}, progress={"player_level": -2})
    data = SaveStore(MemoryStorage(text)).load()
    assert data.checkpoint == Checkpoint(10) and data.progress is None


def test_upgrade_over_hard_cap_is_invalid():
    uid, d = next((u, d) for u, d in UPGRADE_DEFS.items() if d.hard_max_level is not None)
    assert d.hard_max_level is not None
    with pytest.raises(DefinitionError):
        RunProgress(upgrades={uid: d.hard_max_level + 1})
