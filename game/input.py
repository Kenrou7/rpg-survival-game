"""Traduce teclas a acciones del juego."""

from typing import Protocol

import pygame

from game.debug import Cheat
from game.skill_defs import SKILL_DEFS
from game.validation import require

# Movimiento solo con flechas: las letras son habilidades (y trucos en modo debug)
LEFT_KEYS = (pygame.K_LEFT,)
RIGHT_KEYS = (pygame.K_RIGHT,)
UP_KEYS = (pygame.K_UP,)
DOWN_KEYS = (pygame.K_DOWN,)
RESTART_KEYS = (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER)


class KeyState(Protocol):
    def __getitem__(self, key: int) -> bool: ...


def direction_from_keys(pressed: KeyState) -> tuple[int, int]:
    """`pressed` es indexable por código de tecla (ej. pygame.key.get_pressed())."""

    def any_down(direction: tuple[int, ...]) -> bool:
        return any(pressed[k] for k in direction)

    dx = int(any_down(RIGHT_KEYS)) - int(any_down(LEFT_KEYS))
    dy = int(any_down(DOWN_KEYS)) - int(any_down(UP_KEYS))
    return dx, dy


def is_restart_key(key: int) -> bool:
    return key in RESTART_KEYS


# Elección de mejoras
CHOICE_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
}
PREV_KEYS = (pygame.K_LEFT, pygame.K_UP)
NEXT_KEYS = (pygame.K_RIGHT, pygame.K_DOWN)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

# Habilidades (durante la partida): un espacio por habilidad, en el orden de SKILL_DEFS
SKILL_KEYS = {pygame.K_q: 0, pygame.K_w: 1, pygame.K_e: 2, pygame.K_r: 3}

# Pausa (durante la partida) y vuelta al menú (desde el Game over)
PAUSE_KEYS = (pygame.K_ESCAPE, pygame.K_p)
MENU_KEYS = (pygame.K_ESCAPE,)

# Tutorial: saltearlo entero (no Esc: el tutorial pide poner pausa con Esc).
# Enter o Espacio (CONFIRM_KEYS) pasan al cartel siguiente.
SKIP_TUTORIAL_KEYS = (pygame.K_s,)

# Silenciar la música: en cualquier pantalla
MUTE_KEYS = (pygame.K_m,)
LANGUAGE_KEYS = (pygame.K_l,)  # en el menú de inicio: idioma siguiente

# Tienda (desde el menú o el Game over)
SHOP_KEYS = (pygame.K_t,)
SHOP_BACK_KEYS = (pygame.K_t, pygame.K_ESCAPE, pygame.K_BACKSPACE)
SHOP_BUY_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
    pygame.K_KP4: 3,
}

# Modo debug (game/debug.py): F1 lo prende, F2 muestra las teclas, letras = trucos
DEBUG_TOGGLE_KEYS = (pygame.K_F1,)
DEBUG_HELP_KEYS = (pygame.K_F2,)
CHEAT_KEYS = {
    pygame.K_i: Cheat.GOD,
    pygame.K_h: Cheat.HEAL,
    pygame.K_k: Cheat.KILL_ALL,
    pygame.K_n: Cheat.NEXT_LEVEL,
    pygame.K_b: Cheat.NEXT_BOSS,
    pygame.K_x: Cheat.LEVEL_UP,
    pygame.K_g: Cheat.COINS,
    pygame.K_t: Cheat.SPEED,
}
# Menú principal con debug: flechas cambian el nivel de inicio (Shift = de a 10)
START_LEVEL_KEYS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}

require(
    len(SKILL_DEFS) <= len(SKILL_KEYS),
    "habilidades",
    f"hay {len(SKILL_DEFS)} habilidades y {len(SKILL_KEYS)} teclas en SKILL_KEYS",
)
require(
    not set(SKILL_KEYS) & set(CHEAT_KEYS),
    "modo debug",
    "las teclas de habilidad no pueden ser trucos",
)
require(
    set(CHEAT_KEYS.values()) == set(Cheat),
    "modo debug",
    "cada truco necesita su tecla en CHEAT_KEYS",
)
require(
    not set(SKIP_TUTORIAL_KEYS) & {*SKILL_KEYS, *PAUSE_KEYS, *CONFIRM_KEYS, *MUTE_KEYS},
    "tutorial",
    "la tecla de saltear no puede ser de habilidad, pausa, confirmar ni silenciar",
)
