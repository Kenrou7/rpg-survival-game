"""Dibujado de la intro: el cuadro de texto actual sobre el fondo del farol, con fundido.

El texto de cada cuadro se arma una vez por idioma y se guarda; por frame solo
se le cambia la opacidad y se blitea.
"""

from collections.abc import Callable

import pygame

from game import palette as pal
from game.i18n import language, t
from game.intro import Intro

TEXT_MARGIN = 160  # px libres a cada lado del texto
LINE_GAP = 12  # px entre líneas
HINT_BOTTOM = 40  # px del aviso "cualquier tecla" al borde de abajo


def wrap_lines(text: str, max_width: int, measure: Callable[[str], int]) -> list[str]:
    """Corta el texto en líneas que entren en `max_width` (según `measure`).

    "\\n" fuerza un corte. Una palabra sola más ancha que el máximo va en su línea.
    """
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if line and measure(candidate) > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


class IntroRenderer:
    def __init__(self, font: pygame.font.Font, hint_font: pygame.font.Font) -> None:
        self.font = font
        self.hint_font = hint_font
        self._cache: dict[tuple[str, str], pygame.Surface] = {}

    def _frame_surface(self, key: str, width: int) -> pygame.Surface:
        cache_key = (language(), key)
        if cache_key not in self._cache:
            lines = wrap_lines(t(key), width, lambda s: self.font.size(s)[0])
            rendered = [self.font.render(line, True, pal.TEXT) for line in lines]
            height = sum(r.get_height() for r in rendered) + LINE_GAP * (len(rendered) - 1)
            surf = pygame.Surface((width, height), pygame.SRCALPHA)
            y = 0
            for r in rendered:
                surf.blit(r, r.get_rect(midtop=(width // 2, y)))
                y += r.get_height() + LINE_GAP
            self._cache[cache_key] = surf
        return self._cache[cache_key]

    def draw(self, screen: pygame.Surface, intro: Intro) -> None:
        w, h = screen.get_size()
        text = self._frame_surface(intro.text_key, w - 2 * TEXT_MARGIN)
        text.set_alpha(round(255 * intro.alpha))
        screen.blit(text, text.get_rect(center=(w // 2, h // 2)))
        hint = self.hint_font.render(t("intro.hint"), True, pal.TEXT_DIM)
        screen.blit(hint, hint.get_rect(midbottom=(w // 2, h - HINT_BOTTOM)))
