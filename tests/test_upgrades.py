import random

import pygame
import pytest

from game import config
from game.bot import pick_by_priority
from game.controls import handle_event
from game.enemy import Enemy
from game.level_up import LevelUpChoices
from game.player import Player
from game.progress import apply_upgrade_levels
from game.sim_defs import BOT
from game.state import GameState
from game.ui import upgrade_card_rects
from game.upgrade_defs import FILLER_DEFS, MAX_ARMOR, SOFT_CAP_FACTOR, UPGRADE_DEFS
from game.upgrades import (
    CardText,
    Modifiers,
    apply_upgrade,
    at_hard_cap,
    available_upgrades,
    card_text,
    roll_offer,
)
from game.weapons import Projectile, create_weapon, resolve_hits
from game.xp import Gem


def state_choosing(seed=0, levels=1):
    """GameState con `levels` subidas de nivel pendientes y la primera oferta en pantalla."""
    s = GameState(seed=seed)
    for _ in range(levels):
        s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    assert s.choosing
    return s


# --- Tiradas ----------------------------------------------------------------


HARD_CAPS: dict[str, int] = {
    uid: d.hard_max_level for uid, d in UPGRADE_DEFS.items() if d.hard_max_level is not None
}
HARD_CAPPED = {uid: UPGRADE_DEFS[uid] for uid in HARD_CAPS}


def all_at_hard_cap() -> dict[str, int]:
    return dict(HARD_CAPS)


def test_offer_never_repeats_and_never_includes_hard_capped():
    rng = random.Random(1)
    for _ in range(500):
        levels = {uid: rng.randint(0, d.hard_max_level or 30) for uid, d in UPGRADE_DEFS.items()}
        offer = roll_offer(rng, levels, 3)
        assert len(offer) == len(set(offer)) == 3
        assert all(
            not at_hard_cap(levels[uid], UPGRADE_DEFS[uid]) for uid in offer if uid in UPGRADE_DEFS
        )
        assert len([uid for uid in offer if uid in UPGRADE_DEFS]) == min(
            3, len(available_upgrades(levels))
        )


def test_upgrade_past_max_level_is_still_offered_with_reduced_value():
    d = UPGRADE_DEFS["damage"]
    levels = {"damage": d.max_level}
    assert "damage" in available_upgrades(levels)
    p, mods = Player(0, 0, 300, 16), Modifiers()
    apply_upgrade("damage", p, mods, levels)
    assert levels["damage"] == d.max_level + 1
    assert mods.damage_mult == pytest.approx(1 + d.value * SOFT_CAP_FACTOR)


def test_card_shows_extra_level_and_reduced_value():
    d = UPGRADE_DEFS["damage"]
    assert card_text("damage", {}) == CardText(
        "Llama viva", "+20% daño", f"Nivel 1 de {d.max_level}"
    )
    extra = card_text("damage", {"damage": d.max_level})
    assert extra.title == f"Llama viva +{d.max_level + 1}"
    assert extra.description == "+10% daño"


def test_card_mentions_hard_cap_and_fillers():
    d = UPGRADE_DEFS["move_speed"]
    assert f"tope {d.hard_max_level}" in card_text("move_speed", {"move_speed": d.max_level}).level
    assert card_text("rest", {}) == CardText("Respiro", "Cura 30 de vida", "Relleno")


@pytest.mark.parametrize("uid", sorted(HARD_CAPPED))
def test_no_upgrade_goes_past_its_hard_cap(uid):
    p, mods, levels = Player(0, 0, 300, 16), Modifiers(), dict[str, int]()
    for _ in range(HARD_CAPS[uid]):
        assert uid in available_upgrades(levels)
        apply_upgrade(uid, p, mods, levels)
    assert uid not in available_upgrades(levels)
    with pytest.raises(ValueError):
        apply_upgrade(uid, p, mods, levels)


def test_hard_caps_bound_the_stats():
    p, mods, levels = Player(0, 0, 300, 16), Modifiers(), dict[str, int]()
    for uid, cap in HARD_CAPS.items():
        for _ in range(cap):
            apply_upgrade(uid, p, mods, levels)
    assert 1 + mods.extra_projectiles <= config.MAX_PROJECTILES
    assert p.armor == pytest.approx(MAX_ARMOR) and p.armor < 1
    assert mods.move_speed_mult == pytest.approx(
        1 + UPGRADE_DEFS["move_speed"].total_at(HARD_CAPS["move_speed"])
    )


def test_all_hard_capped_offers_fillers():
    rng = random.Random(0)
    offer = roll_offer(rng, all_at_hard_cap(), 3, HARD_CAPPED)
    assert offer == list(FILLER_DEFS)[:3]


def test_fillers_pad_offer_to_three_choices():
    levels = all_at_hard_cap()
    levels.pop("pickup")
    offer = roll_offer(random.Random(0), levels, 3, HARD_CAPPED)
    assert offer[0] == "pickup" and len(offer) == 3 and set(offer[1:]) <= set(FILLER_DEFS)


def test_all_capped_level_up_shows_fillers_and_they_work():
    choices = LevelUpChoices(random.Random(0), HARD_CAPPED)
    choices.levels = all_at_hard_cap()
    p = Player(0, 0, 300, 16, max_hp=100)
    p.hp = 10
    choices.queue(2)
    choices.queue(3)
    choices.next_offer()
    assert choices.offer == list(FILLER_DEFS)
    assert choices.choose(choices.offer.index("rest"), p) == 0
    assert p.hp == 10 + FILLER_DEFS["rest"].heal
    assert choices.choose(choices.offer.index("purse"), p) == FILLER_DEFS["purse"].coins
    assert not choices.choosing


def test_choosing_a_coin_filler_adds_run_coins():
    s = state_choosing()
    s.upgrades.offer = ["purse"]
    s.choose(0)
    assert s.run_coins == FILLER_DEFS["purse"].coins


def test_offer_without_upgrades_nor_fillers_does_not_pause():
    rng = random.Random(0)
    assert roll_offer(rng, all_at_hard_cap(), 3, HARD_CAPPED, {}) == []


def test_long_run_always_offers_three_choices():
    """Una partida larga (más subidas de nivel que en 20 min) nunca se queda sin opciones."""
    s = GameState(seed=3)
    for _ in range(300):
        s.experience.add(s.experience.needed - s.experience.xp)
        s.update(1 / 60)
        offer = s.upgrades.offer
        assert offer is not None and len(offer) == config.UPGRADE_CHOICES
        s.choose(pick_by_priority(offer, BOT.upgrade_priority))
    for uid, d in UPGRADE_DEFS.items():
        assert d.hard_max_level is None or s.upgrades.levels.get(uid, 0) <= d.hard_max_level


# --- Efectos --------------------------------------------------------------------


def apply(uid, times=1):
    p, mods = Player(0, 0, 300, 16, max_hp=100), Modifiers()
    levels: dict[str, int] = {}
    for _ in range(times):
        apply_upgrade(uid, p, mods, levels)
    assert levels[uid] == times
    return p, mods


def test_damage_upgrade_increases_projectile_damage():
    _, mods = apply("damage", 2)
    assert mods.damage_mult == pytest.approx(1.4)
    w = create_weapon("magic_bolt")
    shot = w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)[0]
    assert shot.damage == pytest.approx(10 * 1.4)


def test_fire_rate_upgrade_shortens_cooldown():
    _, mods = apply("fire_rate")
    w = create_weapon("magic_bolt")
    w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)
    assert w.cooldown_left == pytest.approx(0.8 / 1.15)


def test_move_speed_upgrade():
    p, _ = apply("move_speed", 3)
    assert p.speed == pytest.approx(300 * 1.3)


def test_max_hp_upgrade_raises_max_and_heals():
    p = Player(0, 0, 300, 16, max_hp=100)
    p.hp = 50
    apply_upgrade("max_hp", p, Modifiers(), {})
    assert (p.max_hp, p.hp) == (120, 70)
    p.hp = 115
    apply_upgrade("max_hp", p, Modifiers(), {})
    assert (p.max_hp, p.hp) == (140, 135)


def test_pickup_upgrade_widens_radius_in_state():
    s = GameState(seed=0)
    p = s.player
    gem = Gem(p.x + config.PICKUP_RADIUS + 20, p.y, 1, 6)
    s.gems.append(gem)
    s.update(1 / 60)
    assert gem.x == p.x + config.PICKUP_RADIUS + 20  # fuera del radio base
    apply_upgrade("pickup", p, s.upgrades.mods, s.upgrades.levels)
    s.update(1 / 60)
    assert gem.x < p.x + config.PICKUP_RADIUS + 20  # ahora la atrae


def test_projectile_upgrade_adds_projectiles_in_a_fan():
    _, mods = apply("projectiles", 2)
    w = create_weapon("magic_bolt")
    shots = w.update(0, Player(0, 0, 1, 1), [Enemy(100, 0, 0, 14, 10, hp=5)], mods)
    assert len(shots) == 3
    angles = sorted(round(pygame.math.Vector2(s.vx, s.vy).as_polar()[1], 3) for s in shots)
    assert angles[1] == pytest.approx(0, abs=1e-6)  # el del medio apunta al objetivo
    assert angles[0] < 0 < angles[2]


def test_regen_heals_over_time_up_to_max():
    p, _ = apply("regen", 2)  # 1 vida/s
    p.hp = 50
    for _ in range(60 * 3):
        p.tick(1 / 60)
    assert p.hp == 53
    p.hp = p.max_hp
    p.tick(5)
    assert p.hp == p.max_hp


def test_regen_does_not_revive():
    p, _ = apply("regen", 2)
    p.hp = 0
    p.tick(10)
    assert not p.alive


def test_armor_reduces_damage_but_not_to_zero():
    p, _ = apply("armor", 5)  # 40%
    p.take_damage(10)
    assert p.hp == 100 - 6
    p.invulnerable_for = 0
    p.take_damage(1)
    assert p.hp == 100 - 6 - 1


def test_pierce_goes_through_n_enemies_once_each():
    _, mods = apply("pierce", 2)
    assert mods.pierce == 2
    w = create_weapon("magic_bolt")
    enemies = [Enemy(100, 0, 0, 14, 10, hp=100) for _ in range(4)]
    shot = w.update(0, Player(0, 0, 1, 1), enemies, mods)[0]
    shot.x, shot.y = 100, 0  # encima de los cuatro
    resolve_hits([shot], enemies)
    assert [e.hp for e in enemies] == [90, 90, 90, 100] and not shot.alive
    single = Projectile(100, 0, 0, 0, 10, 5, 100, pierce=1)
    resolve_hits([single], enemies[:1])
    resolve_hits([single], enemies[:1])  # el mismo enemigo en el frame siguiente: no repite
    assert enemies[0].hp == 80 and single.alive


def test_every_defined_upgrade_has_known_effect():
    from game.upgrades import EFFECTS

    for uid, d in UPGRADE_DEFS.items():
        assert d.effect in EFFECTS, uid
        assert d.max_level >= 1


# --- Pausa y encadenado ---------------------------------------------------------


def test_game_paused_while_choosing():
    s = state_choosing()
    e = Enemy(s.player.x + 300, s.player.y, 100, 14, 10, hp=10**6)
    s.enemies.append(e)
    before = (e.x, e.y, s.elapsed, s.player.x)
    for _ in range(30):
        s.update(1 / 60, (1, 0))
    assert (e.x, e.y, s.elapsed, s.player.x) == before


def test_multiple_level_ups_chain_choices():
    s = state_choosing(levels=3)
    assert s.upgrades.pending == 3
    s.choose(0)
    assert s.choosing and s.upgrades.pending == 2
    s.choose(1)
    s.choose(2)
    assert not s.choosing and s.upgrades.pending == 0
    assert sum(s.upgrades.levels.values()) == 3


# --- Teclado y mouse ------------------------------------------------------------


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_choose_with_number_keys():
    s = state_choosing()
    picked = s.upgrades.offer[1]
    handle_event(s, key(pygame.K_2))
    assert s.upgrades.levels == {picked: 1} and not s.choosing


def test_choose_with_arrows_and_enter():
    s = state_choosing()
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_RIGHT))
    handle_event(s, key(pygame.K_LEFT))
    assert s.upgrades.selected == 1
    handle_event(s, key(pygame.K_LEFT))
    handle_event(s, key(pygame.K_LEFT))  # da la vuelta
    assert s.upgrades.selected == len(s.upgrades.offer) - 1
    picked = s.upgrades.offer[s.upgrades.selected]
    handle_event(s, key(pygame.K_RETURN))
    assert s.upgrades.levels == {picked: 1}


def test_choose_with_mouse():
    s = state_choosing()
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, len(s.upgrades.offer))
    handle_event(
        s,
        pygame.event.Event(pygame.MOUSEMOTION, pos=rects[2].center, rel=(0, 0), buttons=(0, 0, 0)),
    )
    assert s.upgrades.selected == 2
    picked = s.upgrades.offer[0]
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rects[0].center, button=1))
    assert s.upgrades.levels == {picked: 1}


def test_click_outside_cards_does_nothing():
    s = state_choosing()
    handle_event(s, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1))
    assert s.choosing and s.upgrades.levels == {}


def test_cards_do_not_overlap_and_fit_screen():
    rects = upgrade_card_rects(config.SCREEN_WIDTH, config.SCREEN_HEIGHT, 3)
    screen = pygame.Rect(0, 0, config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
    assert all(screen.contains(r) for r in rects)
    assert not rects[0].colliderect(rects[1]) and not rects[1].colliderect(rects[2])


def test_choose_without_offer_is_an_error():
    s = GameState(seed=0)
    assert not s.choosing
    with pytest.raises(RuntimeError):
        s.upgrades.choose(0, s.player)


def test_move_selection_without_offer_does_nothing():
    s = GameState(seed=0)
    s.move_selection(1)
    assert s.upgrades.selected == 0


def test_level_ups_without_upgrades_nor_fillers_are_discarded():
    choices = LevelUpChoices(random.Random(0), HARD_CAPPED, fillers={})
    choices.levels = all_at_hard_cap()
    choices.queue(2)
    choices.queue(3)
    choices.next_offer()
    assert not choices.choosing
    assert choices.pending == 0


def test_restoring_levels_over_the_hard_cap_stops_at_the_cap():
    uid, cap = next(iter(HARD_CAPS.items()))
    p = Player(0, 0, 300, 16, max_hp=100)
    levels: dict[str, int] = {}
    apply_upgrade_levels({uid: cap + 5}, p, Modifiers(), levels, HARD_CAPPED)
    assert levels[uid] == cap
