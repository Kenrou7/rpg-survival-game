"""Tutorial guiado para jugadores nuevos: qué cartel se ve y cuándo. Sin dibujado.

Los pasos están en game/tutorial_defs.py. La partida avisa lo que pasa
(`notify`) y lo que hace el jugador (`perform`); el tutorial muestra de a un
cartel (`current`) y encola los demás. Mientras hay un cartel la partida está
frenada (GameState.in_play). Lo visto y si se salteó se guardan en el perfil
(`TutorialProgress`), así se muestra una sola vez.
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from game.tutorial_defs import TUTORIAL_STEPS, Action, Trigger, TutorialStep

log = logging.getLogger(__name__)


class Positioned(Protocol):
    x: float
    y: float


def any_near(center: Positioned, others: Iterable[Positioned], distance: float) -> bool:
    """Si alguno está a menos de `distance` de `center` (para "primer enemigo cerca")."""
    d2 = distance * distance
    return any((o.x - center.x) ** 2 + (o.y - center.y) ** 2 < d2 for o in others)


@dataclass(frozen=True)
class TutorialProgress:
    """Lo guardado: ids de los pasos vistos y si el jugador salteó el tutorial."""

    seen: tuple[str, ...] = ()
    skipped: bool = False

    def __post_init__(self) -> None:
        if not all(isinstance(s, str) for s in self.seen):
            raise TypeError(f"seen tiene que ser una lista de textos: {self.seen!r}")
        if not isinstance(self.skipped, bool):
            raise TypeError(f"skipped tiene que ser true o false: {self.skipped!r}")


class Tutorial:
    def __init__(
        self,
        progress: TutorialProgress,
        steps: Iterable[TutorialStep] = TUTORIAL_STEPS,
        enabled: bool = True,
    ) -> None:
        """Sin `enabled` no aparece nunca (tests de otros sistemas: la partida no se frena)."""
        self.steps = tuple(steps)
        self.enabled = enabled
        self.load(progress)

    def load(self, progress: TutorialProgress) -> None:
        known = {s.id for s in self.steps}
        self.seen = {s for s in progress.seen if s in known}  # pasos que ya no existen: fuera
        self.skipped = progress.skipped
        self.current: TutorialStep | None = None
        self.queue: list[TutorialStep] = []
        self._update_waiting()

    @property
    def progress(self) -> TutorialProgress:
        ids = tuple(s.id for s in self.steps if s.id in self.seen)  # en el orden de los pasos
        return TutorialProgress(ids, self.skipped)

    @property
    def finished(self) -> bool:
        return self.skipped or len(self.seen) == len(self.steps)

    def waits_for(self, trigger: Trigger) -> bool:
        """Si avisar `trigger` mostraría algo (para no medir distancias cada frame de más)."""
        return trigger in self._waiting

    def notify(self, trigger: Trigger) -> None:
        """Pasó algo en la partida: encola los pasos que estaban esperando eso."""
        if not self.waits_for(trigger):
            return
        for step in self.steps:
            if step.trigger is trigger and self._ready(step):
                self.queue.append(step)
        self._show_next()

    def advance(self) -> bool:
        """Enter o Espacio: cierra el cartel si no espera una acción. True si lo cerró."""
        step = self.current
        if step is None or step.action is not None:
            return False
        self._complete(step)
        return True

    def perform(self, action: Action) -> bool:
        """El jugador hizo `action`: si el cartel la pedía, sigue solo. True si lo cerró."""
        step = self.current
        if step is None or step.action is not action:
            return False
        self._complete(step)
        return True

    def skip(self) -> None:
        """Tecla de saltear: termina todo el tutorial."""
        self.skipped = True
        self.current = None
        self.queue.clear()
        self._update_waiting()
        log.info("Tutorial salteado")

    def reset(self) -> None:
        """ "Repetir tutorial": se olvida lo visto y arranca desde el principio."""
        self.load(TutorialProgress())

    # --- Interno ---------------------------------------------------------------

    def _ready(self, step: TutorialStep) -> bool:
        """Todavía no se vio ni está en camino, y el paso previo ya se vio."""
        return (
            step.id not in self.seen
            and step is not self.current
            and step not in self.queue
            and (step.after is None or step.after in self.seen)
        )

    def _complete(self, step: TutorialStep) -> None:
        self.seen.add(step.id)
        self.current = None
        # Los que siguen solos van primero: continúan lo que el jugador estaba leyendo.
        follow = [s for s in self.steps if s.trigger is Trigger.NEXT and s.after == step.id]
        self.queue[:0] = [s for s in follow if self._ready(s)]
        self._update_waiting()
        self._show_next()

    def _show_next(self) -> None:
        if self.current is None and self.queue:
            self.current = self.queue.pop(0)

    def _update_waiting(self) -> None:
        """Los triggers que todavía pueden mostrar algo (vacío si terminó o está apagado)."""
        if not self.enabled or self.finished:
            self._waiting: frozenset[Trigger] = frozenset()
            return
        self._waiting = frozenset(
            s.trigger
            for s in self.steps
            if s.id not in self.seen and (s.after is None or s.after in self.seen)
        )
