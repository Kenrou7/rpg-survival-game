"""Layout de UI compartido entre el dibujado y el manejo de clics."""

import pygame

from game import config


def upgrade_card_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    w, h, gap = config.UPGRADE_CARD_W, config.UPGRADE_CARD_H, config.UPGRADE_CARD_GAP
    total = n * w + (n - 1) * gap
    left = (screen_w - total) // 2
    top = (screen_h - h) // 2 + 30
    return [pygame.Rect(left + i * (w + gap), top, w, h) for i in range(n)]


def _column_rects(
    screen_w: int, screen_h: int, n: int, row: tuple[int, int, int]
) -> list[pygame.Rect]:
    """`n` filas (ancho, alto, separación) apiladas y centradas, un poco abajo del centro."""
    w, h, gap = row
    total = n * h + (n - 1) * gap
    left = (screen_w - w) // 2
    top = (screen_h - total) // 2 + 20
    return [pygame.Rect(left, top + i * (h + gap), w, h) for i in range(n)]


def shop_row_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    row = (config.SHOP_ROW_W, config.SHOP_ROW_H, config.SHOP_ROW_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def menu_button_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones de la pausa y de "¿Partida nueva?", centrados."""
    row = (config.MENU_BUTTON_W, config.MENU_BUTTON_H, config.MENU_BUTTON_GAP)
    return _column_rects(screen_w, screen_h, n, row)


def main_menu_rects(screen_w: int, screen_h: int, n: int) -> list[pygame.Rect]:
    """Botones del menú de inicio: anclados abajo, así el sereno y el título siempre entran."""
    w, h, gap = config.MENU_BUTTON_W, config.MENU_BUTTON_H, config.MENU_BUTTON_GAP
    left = (screen_w - w) // 2
    top = screen_h - config.MAIN_MENU_BOTTOM_MARGIN - n * h - (n - 1) * gap
    return [pygame.Rect(left, top + i * (h + gap), w, h) for i in range(n)]
