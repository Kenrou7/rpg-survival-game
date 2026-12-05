"""Pantallas del juego y menús de opciones (inicio, pausa, tienda). Sin dibujado."""

from collections.abc import Sequence
from enum import Enum, auto
from typing import Generic, TypeVar

T = TypeVar("T")


class Screen(Enum):
    """Pantalla activa. La pausa y la elección de mejoras son overlays de PLAYING."""

    MENU = auto()
    PLAYING = auto()
    GAME_OVER = auto()
    SHOP = auto()
    CONFIRM_NEW = auto()  # "¿Partida nueva?" cuando hay progreso guardado


class MenuOption(Enum):
    CONTINUE = auto()  # solo si hay progreso guardado
    PLAY = auto()  # "Jugar", o "Partida nueva" si hay progreso (pide confirmación)
    SHOP = auto()
    TUTORIAL = auto()  # "Repetir tutorial": lo vuelve a mostrar desde el principio
    LANGUAGE = auto()  # pasa al idioma siguiente y lo guarda


class ConfirmOption(Enum):
    CANCEL = auto()  # primero: Enter por error no borra nada
    CONFIRM = auto()


class PauseOption(Enum):
    RESUME = auto()
    UPGRADES = auto()  # "Mejoras (N)": elegir las pendientes de a una
    SHOP = auto()  # tienda permanente en medio de la partida
    VOLUME = auto()  # pasa al siguiente volumen de la música
    MENU = auto()


class Selection(Generic[T]):  # noqa: UP046 - target py311: sin sintaxis de genéricos PEP 695
    """Lista de opciones con una elegida; las flechas dan la vuelta."""

    def __init__(self, items: Sequence[T]) -> None:
        if not items:
            raise ValueError("Un menú necesita al menos una opción")
        self.items = list(items)
        self.selected = 0

    @property
    def current(self) -> T:
        return self.items[self.selected]

    def reset(self) -> None:
        self.selected = 0

    def select(self, index: int) -> None:
        self.selected = index

    def move_selection(self, delta: int) -> None:
        self.selected = (self.selected + delta) % len(self.items)
