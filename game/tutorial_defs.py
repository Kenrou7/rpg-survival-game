"""Pasos del tutorial para jugadores nuevos (game/tutorial.py). Solo datos.

Cada paso aparece la primera vez que pasa su `trigger`, si el paso `after` ya
se vio. Los que tienen `trigger=Trigger.NEXT` siguen solos al anterior. Los
pasos con `action` esperan a que el jugador la haga (por ejemplo, poner pausa);
los demás se cierran con Enter o Espacio. Los textos son claves de game/i18n.
"""

from dataclasses import dataclass
from enum import Enum, auto

from game.i18n import require_keys
from game.validation import require, require_positive


class Trigger(Enum):
    """Lo que pasa en la partida y hace aparecer un paso."""

    NEXT = auto()  # apenas se cierra el paso `after`
    START = auto()  # empieza una partida
    ENEMY_NEAR = auto()  # un enemigo a menos de ENEMY_NEAR_DISTANCE del jugador
    GEM_DROPPED = auto()
    GEM_COLLECTED = auto()
    LEVEL_UP = auto()
    COIN_DROPPED = auto()


class Action(Enum):
    """Lo que tiene que hacer el jugador para que un paso siga solo."""

    PAUSE = auto()  # poner pausa
    OPEN_UPGRADES = auto()  # entrar en "Mejoras" desde la pausa
    CHOOSE_UPGRADE = auto()
    OPEN_SHOP = auto()  # abrir la tienda desde la pausa


class Target(Enum):
    """Lo que señala el cartel con la flecha."""

    NONE = auto()
    PLAYER = auto()
    ENEMY = auto()  # el más cercano al jugador
    GEM = auto()
    COIN = auto()
    XP_BAR = auto()
    PLAYER_LEVEL = auto()  # el "Nivel de jugador N" del HUD
    UPGRADES_OPTION = auto()  # el botón "Mejoras (N)" de la pausa
    SHOP_OPTION = auto()  # el botón "Tienda" de la pausa


@dataclass(frozen=True)
class TutorialStep:
    id: str
    text: str  # clave de game/i18n; puede usar {option}: el nombre del botón señalado
    trigger: Trigger
    target: Target = Target.NONE
    after: str | None = None  # paso que tiene que haberse visto antes
    action: Action | None = None

    def __post_init__(self) -> None:
        owner = f"tutorial {self.id!r}"
        require(bool(self.id), "tutorial", "un paso sin id")
        require(
            self.trigger is not Trigger.NEXT or self.after is not None,
            owner,
            "un paso NEXT necesita `after`",
        )


ENEMY_NEAR_DISTANCE = 320.0  # px: "primer enemigo cerca" (se ve dentro de la luz del farol)

TUTORIAL_STEPS: tuple[TutorialStep, ...] = (
    TutorialStep("you", "tutorial.you", Trigger.START, Target.PLAYER),
    TutorialStep("enemy", "tutorial.enemy", Trigger.ENEMY_NEAR, Target.ENEMY, after="you"),
    TutorialStep("gem", "tutorial.gem", Trigger.GEM_DROPPED, Target.GEM, after="you"),
    TutorialStep("xp_bar", "tutorial.xp_bar", Trigger.GEM_COLLECTED, Target.XP_BAR, after="gem"),
    TutorialStep("level", "tutorial.level", Trigger.NEXT, Target.PLAYER_LEVEL, after="xp_bar"),
    TutorialStep(
        "level_up", "tutorial.level_up", Trigger.LEVEL_UP, after="you", action=Action.PAUSE
    ),
    TutorialStep(
        "open_upgrades",
        "tutorial.open_upgrades",
        Trigger.NEXT,
        Target.UPGRADES_OPTION,
        after="level_up",
        action=Action.OPEN_UPGRADES,
    ),
    TutorialStep(
        "choose_upgrade",
        "tutorial.choose_upgrade",
        Trigger.NEXT,
        after="open_upgrades",
        action=Action.CHOOSE_UPGRADE,
    ),
    TutorialStep("coin", "tutorial.coin", Trigger.COIN_DROPPED, Target.COIN, after="you"),
    TutorialStep(
        "coin_pause", "tutorial.coin_pause", Trigger.NEXT, after="coin", action=Action.PAUSE
    ),
    TutorialStep(
        "open_shop",
        "tutorial.open_shop",
        Trigger.NEXT,
        Target.SHOP_OPTION,
        after="coin_pause",
        action=Action.OPEN_SHOP,
    ),
    TutorialStep("shop", "tutorial.shop", Trigger.NEXT, after="open_shop"),
)


def validate(steps: tuple[TutorialStep, ...]) -> None:
    """Ids únicos, `after` a un paso anterior y todos los textos traducidos."""
    seen: set[str] = set()
    for step in steps:
        require(step.id not in seen, "tutorial", f"id repetido: {step.id!r}")
        require(
            step.after is None or step.after in seen,
            f"tutorial {step.id!r}",
            f"`after` tiene que ser un paso anterior (es {step.after!r})",
        )
        seen.add(step.id)
    require_keys("tutorial", (s.text for s in steps))
    require_positive("tutorial", enemy_near_distance=ENEMY_NEAR_DISTANCE)


validate(TUTORIAL_STEPS)
