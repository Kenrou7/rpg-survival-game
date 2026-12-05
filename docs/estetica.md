# Estética: necrópolis a la luz del farol

Guía corta para que todo lo que se dibuje siga el mismo estilo.

## Temática

La historia (el alba robada, las horas del farol, el libro de guardia) y el tono de los textos están en [historia.md](historia.md): es el canon para nombres y descripciones.

**The Last Watchman** (en español, **El último sereno**). Un guardia nocturno de época (capa, gorra, farol y campana, en la transición del gas a la electricidad) recorre una necrópolis en ruinas. La luz de su farol es lo único que lo protege de los muertos que salen de la niebla. Sus armas son herramientas de esa época: la chispa del farol, y más adelante una bobina de descarga, un mortero de aceite y la campana.

| Elemento | Figura | Código |
|----------|--------|--------|
| Jugador | sereno con capa marrón, gorra y farol ámbar | `art_items.sereno` |
| Proyectil | chispa del farol (núcleo claro + halo ámbar) | `art_items.spark` |
| Básico | esqueleto | `art_enemies.skeleton` |
| Arquero | esqueleto con arco tensado | `art_enemies.archer` |
| Rápido | murciélago | `art_enemies.bat` |
| Lobo espectral (interceptor) | lobo gris azulado, bajo y alargado | `art_enemies.wolf` |
| Tanque | gólem de lápidas | `art_enemies.golem` |
| Jefes (cada 10 niveles) | no-muertos de cripta, teñidos con un color de su categoría y tamaño ±10 %. Comunes: espectro, momia, gólem de huesos, naga de huesos, cieno negro translúcido (con huesos adentro), necrófago y vampiro; dos seguidos nunca comparten forma. Especiales (super, mega, divinidad): dracolich, caballero de la muerte y archilich, cada uno con una combinación propia que no se repite. Rasgos por semilla: cuernos, ojos, extremidades, marcas del torso y proporciones. Ojos sin pupila que brillan y fauces con dientes, nunca ojos saltones ni sonrisas. Super jefe: corona y un par de alas óseas. Mega jefe: además halo verde espectral. Divinidad: dos pares de alas | `art_bosses.boss_art`, formas en `art_boss_shapes`, `art_boss_beasts`, `art_boss_specials` |
| Peligros del jefe | todo en magenta maldito: zonas y círculos de invocación (aviso = borde, activo = relleno), líneas de embestida y ráfaga punteadas, rayo como fila de destellos | `art_bosses.hazard_area`, `hazard_dot` |
| Aviso de entrada | "Nivel 50 · Super jefe: …" en magenta, al centro, unos segundos | `render_boss.draw_boss_intro` |
| Proyectil enemigo | bola maldita (halo magenta + núcleo claro) | `art_items.curse_bolt` |
| Aviso de disparo / embestida | anillo magenta alrededor del enemigo (el gólem lo usa antes de embestir) | `art_items.attack_warning` |
| Gema de XP | fragmento de alma cian; fusionada: azul y más grande | `art_items.soul_shard` |
| Moneda | oro viejo | `art_items.old_coin` |
| Mapa | piedra y pasto oscuro, lápidas, huesos, grietas, flores muertas | `art_world.ground_tile` |
| Niebla | lo lejos del farol se oscurece y enfría | `art_world.light_map` |
| Bobina de descarga | rayo azul frío en zigzag que une a los enemigos de la cadena | `render_skills.zigzag` |
| Mortero de aceite | frasco marrón que sube y baja sobre su sombra en el suelo; al caer, destello ámbar y charco de fuego naranja (debajo de los enemigos) | `render_skills.SkillFxRenderer` |
| Campana del sereno | anillo de bronce que se abre desde el jugador | `render_skills.SkillFxRenderer` |
| Íconos de habilidad | arriba a la izquierda, debajo de la vida y las monedas, uno por habilidad con su tecla (Q/W/E) encima y su nivel ("Nv 2") debajo; los que no se aprendieron, apagados; mientras recarga se tapa de arriba hacia abajo y muestra los segundos | `render_skills.draw_skill_hud` |
| Bienvenida a las habilidades | "El sereno recuerda sus batallas" en ámbar sobre el velo de elección, cuántos jefes venció y una fila por habilidad recuperada (ícono, tecla, nombre y nivel) | `render_skills.draw_welcome` |

Los enemigos que vengan siguen la misma línea: élites con aura verde espectral.

## Paleta

Todos los colores viven en `game/palette.py`. Ningún otro módulo define colores (tampoco `config.py`); `EnemyDef.color` también sale de ahí.

- **Noche:** fondo azul-verdoso muy oscuro (`NIGHT`, `GROUND`, `GRASS`).
- **Piedra:** gris-violácea (`STONE`, `STONE_DARK`, `STONE_LIGHT`).
- **Farol / jugador:** cálidos (ámbar `LAMP_GLOW`, capa `COAT`). Lo cálido es del jugador.
- **Peligro:** fríos (hueso `BONE`, violeta `BAT_VIOLET` / `LICH_ROBE`, verde espectral `SPECTRAL`).
- **Ataques enemigos:** magenta maldito (`CURSE`, `CURSE_GLOW`, `CURSE_WARN`). Es exclusivo de proyectiles enemigos y avisos de disparo: ningún enemigo, suelo ni botín lo usa, así se ven siempre.
- **Puntos:** cian (`SOUL`, almas/XP) y oro (`GOLD`, monedas). Ningún enemigo usa cian ni oro brillante.
- **Habilidades del sereno:** azul frío para la descarga (`COIL_ARC`), fuego naranja para el aceite (`OIL_FLAME`, `OIL_BLAST`), bronce para la campana (`BELL_WAVE`). Nunca magenta: ese es de los enemigos.
- **Interfaz:** texto hueso cálido (`TEXT`), paneles de piedra oscura (`PANEL`), selección y título en ámbar (`ACCENT`).

## Siluetas

Cada tipo se reconoce por la forma, no solo por el color:
- esqueleto: cráneo grande + costillas, vertical;
- arquero: el esqueleto con un arco a un costado;
- murciélago: ancho, alas en punta;
- lobo: horizontal y alargado, con cola;
- gólem: bloque de lápidas, macizo y cuadrado;
- jefes: cada forma con su silueta propia (manto rasgado, vendas, mole de huesos, anillos de serpiente, masa translúcida, joroba, capa de murciélago; alas de dragón, armadura con mandoble, túnica con llamas);
- sereno: capa en campana + farol a un costado, que también ilumina.

## Reglas

1. **Contorno oscuro** (`OUTLINE`, `art_common.OUTLINE_W`) en todas las figuras: separa los sprites del suelo y entre sí. Usá las primitivas de `art_common` (`ellipse`, `circle`, `polygon`, que ya lo dibujan).
2. **Pre-render una vez.** Cada figura se dibuja al arrancar (o la primera vez que se pide un radio) y queda en `SpriteBank`; por frame solo se blitea (`fblits`). Nada de primitivas ni cálculo de píxeles por frame. Excepción: los efectos de habilidades (rayo, onda, frasco), que son pocos a la vez porque los limita la recarga.
3. **Tamaño a partir del radio de colisión.** Las funciones de arte reciben el radio de la entidad y dibujan proporcional a él, así el sprite coincide con el hitbox.
4. **Impacto = silueta.** El parpadeo de impacto usa la silueta pre-renderizada (`Sprite.flash`, color `HIT_FLASH`), igual para enemigos y jugador.
5. **Luz.** Una sola superficie pre-renderizada (`light_map`) que multiplica la escena (`BLEND_RGB_MULT`), centrada en el jugador; las franjas que no cubre se oscurecen con `FOG`.
6. **Lo que se tiene que ver siempre va después de la luz:** jugador, chispas, botín, efectos de habilidades, proyectiles enemigos y avisos de disparo. Los enemigos y el suelo van antes, así la niebla los oscurece.
7. **Suelo en tiles** (`config.GROUND_TILE`, `GROUND_VARIANTS` variantes por semilla) con un margen libre en el borde para que no haya costuras.

## Agregar un enemigo nuevo

1. Escribí `def mi_enemigo(r: float, color: Color) -> pygame.Surface` en `art_enemies.py`, partiendo de `canvas(r)`.
2. Registralo en `ENEMY_ART` y poné `sprite="mi_enemigo"` y un color de la paleta en su `EnemyDef`. Si el nombre no existe, el juego falla al arrancar.
3. Mirá cómo queda junto a los demás y con 300 enemigos: `python scripts/bench_render.py` mide el costo de dibujar la escena.
