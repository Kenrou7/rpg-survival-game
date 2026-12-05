"""Niveles de habilidad, subida cada N niveles de jugador, recompensa del jefe, guardado
y bienvenida para los guardados de antes de las habilidades."""

import json
import random
from typing import TypeVar

import pygame
import pytest

from game import config, i18n, wave_defs
from game.controls import handle_event
from game.level_up import LevelUpChoices
from game.progress import RunProgress, bosses_defeated
from game.save import SAVE_VERSION, MemoryStorage, SaveData, SaveStore, dump, parse
from game.skill_defs import (
    SKILL_DEFS,
    SKILL_LEVEL_DAMAGE,
    SKILL_LEVEL_EVERY,
    STARTING_SKILL,
    BellParams,
    CoilParams,
    MortarParams,
    SkillDef,
    params_at,
)
from game.skill_reward import LEARN, UPGRADE, OfferKind, SkillReward
from game.skills import Skill, SkillSlots, recalled_skills
from game.state import GameState
from game.upgrade_defs import FILLER_DEFS, UPGRADE_DEFS
from game.validation import DefinitionError

P = TypeVar("P", CoilParams, MortarParams, BellParams)


def at_level(skill_id: str, level: int, kind: type[P]) -> P:
    p = Skill(skill_id, level=level).params
    assert isinstance(p, kind)
    return p


def grow(base: float, level: int) -> float:
    return base * (1 + SKILL_LEVEL_DAMAGE * (level - 1))


# --- Efecto de cada nivel -----------------------------------------------------------


def test_level_one_uses_the_definition_values():
    for sid, d in SKILL_DEFS.items():
        assert params_at(d, 1) == d.params, sid


def test_coil_level_adds_damage_and_one_more_jump():
    base, lv3 = at_level("coil", 1, CoilParams), at_level("coil", 3, CoilParams)
    assert lv3.damage == pytest.approx(grow(base.damage, 3))
    assert lv3.targets == base.targets + 2
    assert lv3.stun == base.stun and lv3.range == base.range


def test_mortar_level_adds_damage_blast_and_fire_radius():
    base, lv2 = at_level("mortar", 1, MortarParams), at_level("mortar", 2, MortarParams)
    per = SKILL_DEFS["mortar"].per_level
    assert lv2.damage == pytest.approx(grow(base.damage, 2))
    assert lv2.fire_dps == pytest.approx(grow(base.fire_dps, 2))
    assert lv2.blast_radius == pytest.approx(base.blast_radius + per["blast_radius"])
    assert lv2.fire_radius == pytest.approx(base.fire_radius + per["fire_radius"])


def test_bell_level_adds_damage_knockback_and_radius():
    base, lv4 = at_level("bell", 1, BellParams), at_level("bell", 4, BellParams)
    per = SKILL_DEFS["bell"].per_level
    assert lv4.damage == pytest.approx(grow(base.damage, 4))
    assert lv4.knockback == pytest.approx(base.knockback + 3 * per["knockback"])
    assert lv4.radius == pytest.approx(base.radius + 3 * per["radius"])


def test_skill_levels_have_no_cap():
    base = at_level("coil", 1, CoilParams)
    assert at_level("coil", 60, CoilParams).targets == base.targets + 59


@pytest.mark.parametrize(
    "kwargs",
    [
        {"damage_stats": ("speed",)},
        {"damage_stats": ()},
        {"per_level": {"targets": 0.5}},
        {"per_level": {"stun": -1.0}},
    ],
)
def test_skill_growth_definitions_are_validated(kwargs):
    d = SKILL_DEFS["coil"]
    base = {
        "effect": d.effect,
        "cooldown": d.cooldown,
        "params": d.params,
        "damage_stats": d.damage_stats,
    }
    with pytest.raises((DefinitionError, KeyError)):
        SkillDef(**{**base, **kwargs})


# --- Subida cada N niveles de jugador -----------------------------------------------


def test_skill_level_up_every_n_player_levels():
    r = SkillReward(random.Random(0), SkillSlots())
    for level in range(2, 3 * SKILL_LEVEL_EVERY + 2):
        r.on_player_level(level)
    assert r.level_ups == 3


def reach_level(s: GameState, level: int) -> None:
    while s.experience.level < level:
        s.experience.add(s.experience.needed - s.experience.xp)


def test_level_up_offer_comes_before_the_skill_level_up_screen():
    s = GameState(seed=0)
    reach_level(s, SKILL_LEVEL_EVERY)
    s.upgrades.pending = 1  # solo la del nivel 5, para el test
    s.open_pending()
    assert s.upgrades.choosing and not s.skill_reward.choosing
    s.choose(0)
    s.update(1 / 60)
    assert s.skill_reward.choosing and s.skill_reward.kind is OfferKind.LEVEL


def test_skill_level_up_screen_shows_even_with_one_skill():
    s = GameState(seed=0)
    s.skill_reward.level_ups = 1
    s.upgrades.pending = 0
    s.open_pending()
    assert s.skill_reward.offer == [UPGRADE + STARTING_SKILL]
    s.choose(0)
    assert s.skills.levels == {STARTING_SKILL: 2}
    assert not s.choosing and s.skill_reward.level_ups == 0


def test_skill_level_up_card_tells_what_it_gains():
    r = SkillReward(random.Random(0), SkillSlots())
    r.skills.learn("coil", level=1)
    card = r.card(UPGRADE + "coil")
    assert card.title == "Bobina de descarga"
    assert f"+{round(100 * SKILL_LEVEL_DAMAGE)} % daño" in card.description
    assert "Nv 1 a 2" in card.description and "enemigo" in card.level


def missing_glyphs(font: pygame.font.Font, text: str) -> set[str]:
    """Caracteres que la fuente dibuja como el cuadrado de glifo faltante."""
    missing = pygame.image.tobytes(font.render("\ue000", True, (255, 255, 255)), "RGBA")
    return {
        c
        for c in set(text) - {" "}
        if pygame.image.tobytes(font.render(c, True, (255, 255, 255)), "RGBA") == missing
    }


def test_skill_cards_only_use_glyphs_of_the_default_font():
    # La fuente por defecto de pygame no trae "→": en el navegador salía un cuadrado.
    pygame.font.init()
    font = pygame.font.Font(None, config.FONT_SIZE)
    r = SkillReward(random.Random(0), SkillSlots())
    for sid in SKILL_DEFS:
        r.skills.learn(sid, level=1)
    options = [LEARN + sid for sid in SKILL_DEFS] + [UPGRADE + sid for sid in SKILL_DEFS]
    for code in i18n.LANGUAGES:
        i18n.set_language(code)
        for option in options:
            card = r.card(option)
            text = card.title + card.description + card.level
            assert not missing_glyphs(font, text), (code, option)


def test_old_skill_upgrades_are_not_in_the_level_up_pool():
    choices = LevelUpChoices(random.Random(0))
    seen: set[str] = set()
    for _ in range(200):
        choices.pending, choices.offer = 1, None
        choices.next_offer()
        seen.update(choices.offer or [])
    assert seen <= set(UPGRADE_DEFS) | set(FILLER_DEFS)
    assert not any(sid in uid for uid in seen for sid in SKILL_DEFS)


# --- Recompensa del jefe ---------------------------------------------------------


def reward(*owned: str) -> SkillReward:
    slots = SkillSlots()
    for sid in owned:
        slots.learn(sid)
    r = SkillReward(random.Random(0), slots)
    r.queue()
    r.next_offer()
    return r


def test_boss_reward_offers_new_skills_or_level_ups_of_owned():
    r = reward("coil")
    assert r.offer is not None and len(r.offer) == config.SKILL_REWARD_CHOICES
    assert set(r.boss_pool()) == {LEARN + "mortar", LEARN + "bell", UPGRADE + "coil"}
    assert r.kind is OfferKind.BOSS


def test_boss_reward_learn_goes_to_its_own_slot():
    r = reward("coil")
    r.offer = [LEARN + "bell", UPGRADE + "coil"]
    r.choose(0)
    assert r.skills.owned == ["coil", "bell"] and not r.choosing and r.pending == 0


def test_boss_reward_with_every_skill_only_offers_level_ups():
    r = reward(*SKILL_DEFS)
    assert all(o.startswith(UPGRADE) for o in r.boss_pool())
    r.offer = [UPGRADE + "mortar"]
    r.choose(0)
    assert r.skills.levels["mortar"] == 2


def test_boss_reward_without_skill_defs_drops_the_pending_rewards():
    r = SkillReward(random.Random(0), SkillSlots(defs={}))
    r.queue()
    r.queue()
    r.next_offer()
    assert not r.choosing and r.pending == 0


def test_skill_level_up_without_owned_skills_is_dropped():
    r = SkillReward(random.Random(0), SkillSlots())
    r.on_player_level(SKILL_LEVEL_EVERY)
    r.next_level_offer()
    assert not r.choosing and r.level_ups == 0


def test_skill_level_up_choice_raises_the_skill_and_shows_the_next_one():
    slots = SkillSlots()
    slots.learn("coil")
    r = SkillReward(random.Random(0), slots)
    r.on_player_level(SKILL_LEVEL_EVERY)
    r.on_player_level(2 * SKILL_LEVEL_EVERY)
    r.next_level_offer()
    assert r.kind is OfferKind.LEVEL and r.offer == [UPGRADE + "coil"]
    r.choose(0)
    assert slots.levels["coil"] == 2 and r.level_ups == 1 and r.choosing
    r.choose(0)
    assert slots.levels["coil"] == 3 and r.level_ups == 0 and not r.choosing


def test_skill_reward_selection_wraps_around():
    r = reward("coil")
    assert r.offer is not None
    n = len(r.offer)
    r.move_selection(-1)
    assert r.selected == n - 1
    r.move_selection(1)
    assert r.selected == 0
    r.select(2)
    assert r.selected == 2


def test_skill_reward_selection_without_offer_does_nothing():
    r = SkillReward(random.Random(0), SkillSlots())
    r.move_selection(1)
    assert r.selected == 0


def test_skill_reward_choose_without_offer_raises():
    r = SkillReward(random.Random(0), SkillSlots())
    with pytest.raises(RuntimeError):
        r.choose(0)


@pytest.mark.parametrize("index", [-1, config.SKILL_REWARD_CHOICES])
def test_skill_reward_choose_out_of_range_keeps_the_offer(index: int):
    r = reward("coil")
    offer = list(r.offer or [])
    r.choose(index)
    assert r.offer == offer and r.pending == 1 and r.skills.owned == ["coil"]


def test_new_skill_card_shows_its_definition():
    r = reward("coil")
    card = r.card(LEARN + "bell")
    expected = (i18n.t("skill.bell.name"), i18n.t("skill.bell.desc"), "Habilidad nueva")
    assert (card.title, card.description, card.level) == expected


def test_skill_of_a_missing_slot_raises():
    with pytest.raises(KeyError):
        SkillSlots().skill("coil")


def test_skill_level_below_one_is_rejected():
    with pytest.raises(ValueError):
        Skill("coil", level=0)


def test_level_up_card_describes_the_offered_upgrade():
    choices = LevelUpChoices(random.Random(0))
    uid = next(iter(UPGRADE_DEFS))
    card = choices.card(uid)
    assert card.title == i18n.t(f"upgrade.{uid}.name") and card.level.startswith("Nivel 1 de")


def test_boss_defeat_queues_reward_before_level_up_offer():
    s = GameState(seed=1)
    s._on_boss_defeated(1)
    s.experience.add(s.experience.needed - s.experience.xp)
    s.update(1 / 60)
    assert not s.choosing  # subir de nivel y vencer al jefe no interrumpen
    s.open_pending()
    assert s.skill_reward.choosing and s.active_offer is s.skill_reward
    s.choose(0)
    s.update(1 / 60)
    assert s.upgrades.choosing


# --- Guardado ------------------------------------------------------------------


def test_save_roundtrip_keeps_skill_levels_and_pending():
    progress = RunProgress(
        skills={"coil": 3, "bell": 1}, skill_rewards=1, skill_level_ups=2, welcome_bosses=4
    )
    loaded = parse(dump(SaveData(progress=progress))).progress
    assert loaded == progress


def test_continue_restores_skills_and_pending_choices():
    store = SaveStore(MemoryStorage())
    s = GameState(seed=0, store=store)
    s.skills.learn("mortar")
    s.skills.level_up("coil")
    s.skill_reward.pending, s.skill_reward.level_ups = 1, 2
    s._save_progress()
    s2 = GameState(seed=0, store=store)
    s2.continue_run()
    assert s2.skills.levels == {"coil": 2, "mortar": 1}
    assert (s2.skill_reward.pending, s2.skill_reward.level_ups) == (1, 2)


@pytest.mark.parametrize("skills", [{"laser": 1}, {"coil": 0}, {"coil": True}])
def test_invalid_saved_skills_are_rejected(skills):
    with pytest.raises(DefinitionError):
        RunProgress(skills=skills)


@pytest.mark.parametrize("skills", [["coil"], [{"id": "coil", "level": 1}], {"coil": "2"}])
def test_corrupt_saved_skills_drop_progress_but_keep_profile(skills):
    raw = json.loads(dump(SaveData(coins=7, progress=RunProgress())))
    raw["progress"]["skills"] = skills
    data = parse(json.dumps(raw))
    assert data.coins == 7 and data.progress is None


# --- Guardados de antes de las habilidades ---------------------------------------


def v3_save(boss_level: int | None, player_level: int = 3) -> str:
    """Un guardado como los de producción antes de esta carta."""
    return json.dumps(
        {
            "version": 3,
            "coins": 5,
            "shop_levels": {},
            "audio": None,
            "checkpoint": None if boss_level is None else {"boss_level": boss_level},
            "progress": {
                "player_level": player_level,
                "xp": 0,
                "upgrades": {},
                "weapons": [config.STARTING_WEAPON],
                "pending_choices": 0,
            },
        }
    )


def test_bosses_defeated_comes_from_the_saved_boss_level():
    every = wave_defs.BOSS_EVERY
    assert [bosses_defeated(n * every) for n in range(4)] == [0, 1, 2, 3]


def test_old_save_without_bosses_gets_the_starting_skill():
    progress = parse(v3_save(None, player_level=3)).progress
    assert progress is not None
    assert progress.skills == {STARTING_SKILL: 1} and progress.welcome_bosses == 0


def test_old_save_with_one_boss_gets_a_second_skill():
    progress = parse(v3_save(wave_defs.BOSS_EVERY, player_level=4)).progress
    assert progress is not None
    assert len(progress.skills) == 2 and set(progress.skills.values()) == {1}
    assert progress.welcome_bosses == 1 and progress.skill_rewards == 0


def test_old_save_with_more_bosses_than_slots_turns_the_rest_into_levels():
    slots = len(SKILL_DEFS)
    bosses = slots + 2  # la inicial no cuenta: sobran 3 jefes
    progress = parse(v3_save(bosses * wave_defs.BOSS_EVERY, player_level=1)).progress
    assert progress is not None
    assert set(progress.skills) == set(SKILL_DEFS)
    assert sum(progress.skills.values()) == slots + 3
    assert progress.welcome_bosses == bosses


def test_old_save_also_gets_the_skill_levels_of_its_player_level():
    levels = recalled_skills(bosses=0, player_level=3 * SKILL_LEVEL_EVERY + 1)
    assert levels == {STARTING_SKILL: 4}


def test_v2_save_migrates_all_the_way_with_skills():
    v2 = json.loads(v3_save(wave_defs.BOSS_EVERY))
    v2["version"] = 2
    del v2["audio"]
    data = parse(json.dumps(v2))
    assert data.progress is not None and len(data.progress.skills) == 2
    assert json.loads(dump(data))["version"] == SAVE_VERSION == 6


def welcomed_state(store: SaveStore) -> GameState:
    s = GameState(seed=0, store=store)
    s.continue_run()
    return s


def test_welcome_shows_once_after_continuing_an_old_save():
    store = SaveStore(MemoryStorage(v3_save(2 * wave_defs.BOSS_EVERY)))
    s = welcomed_state(store)
    assert s.welcoming and s.welcome_bosses == 2 and len(s.skills.owned) == 3
    elapsed = s.elapsed
    s.update(1 / 60)
    assert s.elapsed == elapsed and not s.use_skill(0)  # pausado mientras se lee
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert not s.welcoming
    assert not welcomed_state(store).welcoming  # quedó guardado: no vuelve a aparecer


def test_new_save_never_shows_the_welcome():
    store = SaveStore(MemoryStorage())
    s = GameState(seed=0, store=store)
    s._save_progress()
    assert not welcomed_state(store).welcoming


def test_dismiss_welcome_without_welcome_does_not_save():
    storage = MemoryStorage()
    s = GameState(seed=0, store=SaveStore(storage))
    before = storage.text
    s.dismiss_welcome()
    assert storage.text == before and not s.welcoming


def test_continue_without_saved_progress_starts_a_fresh_run():
    s = GameState(seed=0, store=SaveStore(MemoryStorage()))
    s.continue_run()
    assert s.game_level.level == 1 and s.experience.level == 1
    assert s.skills.levels == {STARTING_SKILL: 1} and not s.welcoming
