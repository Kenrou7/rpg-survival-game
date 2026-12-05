"""Casos borde de i18n: validación de formatos y detección del idioma del sistema/navegador."""

import sys
import types

import pytest

from game import i18n
from game.i18n import detect_language, require_formats
from game.validation import DefinitionError


def test_require_formats_accepts_values_that_fit_every_language() -> None:
    require_formats("menu.coins", coins=12)


def test_require_formats_fails_when_a_placeholder_has_no_value() -> None:
    with pytest.raises(DefinitionError, match=r"'menu\.coins' no formatea"):
        require_formats("menu.coins", value=12)


def test_require_formats_fails_for_a_missing_key() -> None:
    with pytest.raises(DefinitionError, match="faltan textos"):
        require_formats("no.existe")


@pytest.mark.parametrize(
    ("system", "code"),
    [("es_AR", "es"), ("en_US", "en"), ("de_DE", "en"), (None, "en")],
)
def test_desktop_uses_the_system_locale(
    monkeypatch: pytest.MonkeyPatch, system: str | None, code: str
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (system, "UTF-8"))
    assert detect_language() == code


def test_browser_uses_navigator_language(monkeypatch: pytest.MonkeyPatch) -> None:
    import platform

    window = types.SimpleNamespace(navigator=types.SimpleNamespace(language="es-419"))
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(platform, "window", window, raising=False)
    assert detect_language() == "es"
