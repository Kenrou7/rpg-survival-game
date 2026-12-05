"""Idiomas: validación de los archivos, textos en inglés, selector del menú y guardado."""

import ast
import json
from pathlib import Path

import pygame
import pytest

from game import i18n
from game.boss_gen import generate_boss
from game.controls import handle_event
from game.game_level import GameLevel
from game.i18n import LANGUAGES, match_language, next_language, t, validate
from game.menu import MenuOption
from game.render_hud import game_level_text, hud_texts
from game.render_menus import menu_labels, pause_labels, summary_lines
from game.render_shop import shop_row_lines
from game.save import SAVE_VERSION, MemoryStorage, SaveData, SaveStore, dump, parse
from game.state import GameState
from game.upgrades import CardText, card_text
from game.validation import DefinitionError

GAME = Path(__file__).resolve().parent.parent / "game"


# --- Archivos de idioma -------------------------------------------------------


def test_every_language_has_the_same_keys_and_fields():
    validate(LANGUAGES)  # ya corrió al importar; acá queda explícito
    assert set(LANGUAGES) == {"es", "en"}
    assert set(LANGUAGES["es"]) == set(LANGUAGES["en"])


@pytest.mark.parametrize(
    ("en", "message"),
    [
        ({}, "faltan claves"),
        ({"a": "A", "b": "B"}, "sobran claves"),
        ({"a": "A {name}"}, "otros campos"),
        ({"a": " "}, "vacía"),
    ],
)
def test_incomplete_language_fails_on_load(en, message):
    with pytest.raises(DefinitionError, match=message):
        validate({"es": {"a": "A {n}" if "campos" in message else "A"}, "en": en})


def test_missing_text_for_a_definition_fails():
    with pytest.raises(DefinitionError, match="faltan textos"):
        i18n.require_keys("mejora 'x'", ("upgrade.x.name",))
    with pytest.raises(DefinitionError, match="faltan textos"):
        i18n.require_formats("upgrade.x.desc", value=1)


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError, match="desconocido"):
        i18n.set_language("fr")


def test_numbers_format_the_same_in_both_languages():
    i18n.set_language("en")
    en = t("upgrade.damage.desc", value=0.2)
    i18n.set_language("es")
    assert en == "+20% damage" and t("upgrade.damage.desc", value=0.2) == "+20% daño"


@pytest.mark.parametrize(
    ("tag", "code"),
    [
        ("es-AR", "es"),
        ("es_ES.UTF-8", "es"),
        ("EN-us", "en"),
        ("en", "en"),
        ("fr-FR", "en"),  # sin traducción: inglés
        ("", "en"),
        (None, "en"),
    ],
)
def test_browser_or_system_language_maps_to_a_supported_one(tag, code):
    assert match_language(tag) == code


def test_language_selector_cycles_through_all():
    assert next_language("es") == "en" and next_language("en") == "es"


# --- Textos en inglés ---------------------------------------------------------


def test_english_texts():
    i18n.set_language("en")
    s = GameState(seed=0)
    assert t("game.title") == "The Last Watchman"
    assert card_text("damage", {}) == CardText("Living Flame", "+20% damage", "Level 1 of 5")
    assert hud_texts(s)["level"] == "Player level 1"
    assert summary_lines(s)[0] == "Time survived: 00:00"
    assert pause_labels(s)[next(iter(pause_labels(s)))] == "Resume"
    assert shop_row_lines(s, "damage") == ("Fresh Wick · +10% damage", "Level 0   Cost: 15")


def test_boss_names_are_adapted_and_the_boss_is_the_same():
    spec = generate_boss(50)
    assert spec.name == "Señor de los osarios"
    i18n.set_language("en")
    assert spec.name == "Lord of the Ossuaries"
    assert spec.title == "Stage 50 · Super boss: Lord of the Ossuaries"
    assert game_level_text(GameLevel(50)) == "Stage 50 · Super boss"


# --- Selector del menú y guardado ---------------------------------------------


def _menu(storage: MemoryStorage) -> GameState:
    s = GameState(seed=0, store=SaveStore(storage))
    s.show_menu()
    return s


def test_menu_has_language_button_that_switches_and_is_remembered():
    storage = MemoryStorage()
    s = _menu(storage)
    s.apply_language("es")
    assert menu_labels(s)[MenuOption.LANGUAGE] == "Idioma: Español"
    s.main_menu.select(s.main_menu.items.index(MenuOption.LANGUAGE))
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert i18n.language() == "en"
    assert menu_labels(s)[MenuOption.LANGUAGE] == "Language: English"

    i18n.set_language("es")
    reopened = _menu(storage)
    reopened.apply_language("es")  # el navegador dice español, pero el jugador eligió inglés
    assert i18n.language() == "en"


def test_without_a_choice_the_detected_language_is_used():
    s = _menu(MemoryStorage())
    s.apply_language("en")
    assert i18n.language() == "en" and s.profile.language is None


def test_l_key_switches_language_in_the_menu():
    s = _menu(MemoryStorage())
    handle_event(s, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_l))
    assert i18n.language() == "en" and s.profile.language == "en"


def test_v4_save_migrates_without_a_chosen_language():
    v4 = json.dumps({"version": 4, "coins": 4, "shop_levels": {}, "audio": None, "progress": None})
    data = parse(v4)
    assert data.language is None and data.coins == 4 and data.version == SAVE_VERSION


def test_language_round_trips_and_unknown_one_is_dropped():
    assert parse(dump(SaveData(language="en"))).language == "en"
    raw = json.loads(dump(SaveData()))
    raw["language"] = "xx"
    assert parse(json.dumps(raw)).language is None


# --- Sin textos sueltos en el dibujado ----------------------------------------

# Módulos que arman texto visible. render_debug queda afuera: el modo debug es una
# herramienta de desarrollo que no existe en producción.
TEXT_MODULES = (
    "render.py",
    "render_hud.py",
    "render_menus.py",
    "render_shop.py",
    "render_boss.py",
    "render_skills.py",
    "skill_reward.py",
    "upgrades.py",
    "boss_gen.py",
    "app.py",
)


def _docstrings(tree: ast.AST) -> set[int]:
    ids = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
            ids.add(id(body[0].value))
    return ids


def _not_for_the_player(tree: ast.AST) -> set[int]:
    """Constantes de errores (raise, require…) y de anotaciones de tipo ("Player")."""
    roots: list[ast.AST] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Raise)
            or isinstance(node, ast.Call)
            and getattr(node.func, "id", "").startswith("require")
        ):
            roots.append(node)
        elif isinstance(node, ast.arg | ast.AnnAssign) and node.annotation is not None:
            roots.append(node.annotation)
        elif isinstance(node, ast.FunctionDef) and node.returns is not None:
            roots.append(node.returns)
        elif isinstance(node, ast.Subscript) and getattr(node.value, "id", "") == "Callable":
            roots.append(node)
    return {id(n) for root in roots for n in ast.walk(root)}


def _looks_visible(text: str) -> bool:
    """Texto para el jugador: tiene letras y espacios, mayúsculas o acentos.

    Las claves ("hud.checkpoint", "level") son minúsculas ASCII sin espacios.
    """
    if not any(c.isalpha() for c in text):
        return False
    return " " in text.strip() or any(c.isupper() or ord(c) > 127 for c in text if c.isalpha())


@pytest.mark.parametrize("module", TEXT_MODULES)
def test_no_visible_text_outside_language_files(module):
    tree = ast.parse((GAME / module).read_text(encoding="utf-8"))
    skip = _docstrings(tree) | _not_for_the_player(tree)
    loose = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skip
        and _looks_visible(node.value)
    ]
    assert loose == [], f"{module}: textos fuera de game/i18n: {loose}"
