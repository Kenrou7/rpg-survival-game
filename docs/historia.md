# Historia: el último sereno

Canon del juego. Es la referencia para todo texto, habilidad, mejora o jefe nuevo: si algo no encaja acá, se cambia el texto, no la historia. La estética visual está en [estetica.md](estetica.md).

## Premisa

Fines del siglo XIX. El sereno del pueblo pegado al cementerio enciende los faroles, canta las horas y cuida el sueño de los vivos.

Una noche el amanecer no llega: la necrópolis **se robó el alba** y su corazón la guarda. La niebla apaga los faroles y los muertos se levantan.

## La magia: las horas del farol

La última brasa del alba cayó en el farol del sereno. Su llama guarda todas las horas del día que el mundo perdió. **Cuando el sereno canta una hora, el farol la despierta:**

| Hora | Efecto |
|------|--------|
| El alba | quema y alumbra |
| El mediodía | estalla |
| La madrugada, la hora más fría | congela |
| La campanada | hace temblar a los muertos |

Él no es mago: es un hombre con un farol que no se apaga.

## Las herramientas de época

Las herramientas del sereno canalizan la llama:

| Herramienta | Qué es en la historia | En el juego |
|-------------|-----------------------|-------------|
| La chispa | una brasa del alba | arma inicial (`magic_bolt`, "Chispa del alba") |
| La bobina | la llama corriendo por el cobre | habilidad `coil` |
| El mortero | el mediodía en un frasco | habilidad `mortar` |
| La campana | la campanada | habilidad `bell` |

Las habilidades futuras se nombran como horas. Por ejemplo, congelar: "Escarcha de la madrugada" / "Frost of the Small Hours".

## El libro de guardia

Los serenos anteriores escribieron en el libro de guardia. Ninguno volvió de la necrópolis. Él es el último (de ahí el título: *El último sereno* / *The Last Watchman*).

## El final

El corazón de la necrópolis está partido en dos mitades, que guardan las dos Divinidades (niveles 500 y 1000). Al juntarlas, vuelve el alba.

## Estética del texto

- Frases cortas. Tono melancólico, de época.
- Nada de humor moderno ni jerga de videojuego ("buff", "OP", "loot").
- Todo va en los dos idiomas (`game/i18n/es.py` y `en.py`, con las mismas claves).
- Las mejoras y habilidades se describen con lo que hacen en el juego, pero el nombre sale de este mundo: la llama, las horas, el oficio del sereno.

## Dónde se cuenta

- **Intro** (`game/intro.py`, dibujada en `game/render_intro.py`): cinco cuadros sobre el fondo del farol en la niebla, con fundido. Se ve sola la primera vez, se saltea con cualquier tecla o clic y se repite desde "Historia" en el menú. Textos: claves `intro.*`.
