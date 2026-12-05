"""Definiciones de armas (datos de balance).

Para sumar un arma nueva basta con agregar una entrada acá. `kind` elige la
clase que implementa el comportamiento (ver game/weapons.py → WEAPON_KINDS,
que valida que exista); el resto son sus atributos.
"""

from dataclasses import dataclass

from game.validation import require_non_negative, require_positive


@dataclass(frozen=True)
class WeaponDef:
    kind: str
    name: str
    damage: float
    cooldown: float  # s entre disparos (cadencia)
    projectile_speed: float  # px/s
    range: float  # px: radio para elegir objetivo y distancia máxima del proyectil
    projectile_radius: float
    spread: float  # rad entre proyectiles cuando dispara varios (mejora Multidisparo)

    def __post_init__(self) -> None:
        owner = f"arma {self.name!r}"
        require_positive(
            owner,
            damage=self.damage,
            cooldown=self.cooldown,
            projectile_speed=self.projectile_speed,
            range=self.range,
            projectile_radius=self.projectile_radius,
        )
        require_non_negative(owner, spread=self.spread)


WEAPON_DEFS: dict[str, WeaponDef] = {
    "magic_bolt": WeaponDef(
        kind="projectile",
        name="Chispa del alba",
        damage=10,
        cooldown=0.8,
        projectile_speed=520.0,
        range=450.0,
        projectile_radius=5,
        spread=0.2,
    ),
}
