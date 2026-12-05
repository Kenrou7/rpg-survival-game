"""Intro de la historia (docs/historia.md): cuadros de texto con fundido. Sin dibujado.

Cada cuadro aparece con un fundido, queda un rato y se apaga antes del
siguiente. Se ve sola la primera vez (el perfil guarda que ya se vio), se
saltea entera con cualquier tecla o clic y se repite desde "Historia" en el menú.
"""

from dataclasses import dataclass

from game.i18n import require_keys
from game.validation import require, require_positive


@dataclass(frozen=True)
class IntroDef:
    frames: tuple[str, ...]  # claves de game/i18n, una por cuadro ("\n" separa líneas)
    hold: float  # s que cada cuadro queda entero en pantalla
    fade: float  # s del fundido de entrada (y otro tanto el de salida)

    def __post_init__(self) -> None:
        owner = "intro"
        require(bool(self.frames), owner, "no tiene cuadros")
        require_positive(owner, hold=self.hold, fade=self.fade)
        require_keys(owner, self.frames)

    @property
    def frame_time(self) -> float:
        return self.fade + self.hold + self.fade

    @property
    def duration(self) -> float:
        return self.frame_time * len(self.frames)


INTRO = IntroDef(
    frames=("intro.1", "intro.2", "intro.3", "intro.4", "intro.5"),
    hold=3.2,
    fade=0.8,
)


class Intro:
    """Avance de la intro: qué cuadro va y con qué opacidad."""

    def __init__(self, spec: IntroDef = INTRO) -> None:
        self.spec = spec
        self.elapsed = 0.0
        self.skipped = False

    def tick(self, dt: float) -> None:
        self.elapsed = min(self.elapsed + dt, self.spec.duration)

    def skip(self) -> None:
        self.skipped = True

    @property
    def finished(self) -> bool:
        return self.skipped or self.elapsed >= self.spec.duration

    @property
    def frame(self) -> int:
        """Índice del cuadro en pantalla (el último, una vez terminada)."""
        index = int(self.elapsed // self.spec.frame_time)
        return min(index, len(self.spec.frames) - 1)

    @property
    def text_key(self) -> str:
        return self.spec.frames[self.frame]

    @property
    def alpha(self) -> float:
        """Opacidad del cuadro, de 0 a 1: sube en el fundido de entrada y baja en el de salida."""
        if self.finished:
            return 0.0
        t = self.elapsed - self.frame * self.spec.frame_time
        fade = self.spec.fade
        return max(0.0, min(1.0, t / fade, (self.spec.frame_time - t) / fade))
