"""Constantes de configuración y valores de balance del juego. Colores: game/palette.py."""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
# Título, subtítulo y demás textos visibles: game/i18n (es.py, en.py).
# Tope de dt por frame: evita saltos enormes si el navegador pausa la pestaña.
MAX_DT = 0.1

# Mapa
MAP_WIDTH = 4000
MAP_HEIGHT = 4000

# Jugador
PLAYER_SPEED = 300.0  # px/s
PLAYER_RADIUS = 16

FONT_SIZE = 28

# Estética (colores en game/palette.py)
GROUND_TILE = 256  # px del tile de suelo pre-renderizado
GROUND_VARIANTS = 4  # tiles distintos que se alternan para que no se note la repetición
LIGHT_RADIUS = 260  # px de luz plena alrededor del farol
LIGHT_FALLOFF = 380  # px en los que la luz se apaga hasta la niebla

# Vida del jugador
PLAYER_MAX_HP = 100
PLAYER_INVULNERABILITY = 0.5  # s sin recibir daño después de un golpe

# Enemigos (tipos en game/enemy_defs.py, oleadas en game/wave_defs.py)
ENEMY_SPAWN_MARGIN = 80  # px fuera del borde de la pantalla donde aparecen
MAX_ENEMIES = 300  # el jefe no cuenta para el tope
SEPARATION_STRENGTH = 1.0  # fracción del solapamiento que se corrige por frame

# Feedback de impacto
HIT_FLASH_TIME = 0.1  # s que el enemigo parpadea al recibir daño

# Armas (las definiciones están en game/weapon_defs.py)
STARTING_WEAPON = "magic_bolt"
MAX_PROJECTILES = 200
MAX_ENEMY_PROJECTILES = 120  # proyectiles enemigos vivos (game/enemy_attacks.py)

# Experiencia
XP_BASE = 5  # XP para pasar de nivel 1 a 2
XP_EXPONENT = 1.2  # XP para pasar del nivel n al n+1 = round(XP_BASE * n ** XP_EXPONENT)
GEM_RADIUS = 6
PICKUP_RADIUS = 110.0  # px: dentro de este radio la gema vuela hacia el jugador
GEM_ATTRACT_SPEED = 480.0  # px/s
MAX_GEMS = 150  # si hay más, se fusionan en gemas de mayor valor
GEM_BIG_EXTRA_RADIUS = 3  # px de más con que se dibujan las gemas fusionadas

# Mejoras al subir de nivel (definiciones en game/upgrade_defs.py)
UPGRADE_CHOICES = 3

UPGRADE_CARD_W = 300
UPGRADE_CARD_H = 180
UPGRADE_CARD_GAP = 40

# Jefe
BOSS_BAR_W = 600
BOSS_BAR_H = 16

# Nivel de juego (barra arriba al centro del HUD)
LEVEL_BAR_W = 180
LEVEL_BAR_H = 6

# Monedas (probabilidades por tipo en game/enemy_defs.py)
COIN_RADIUS = 7
MAX_COINS = 100  # si hay más en el piso, se fusionan como las gemas

# Guardado (game/save.py)
SAVE_KEY = "survivor_save_v1"  # clave de localStorage en el navegador
SAVE_FILE = "save.json"  # archivo en desktop, relativo a donde se corre el juego
CHECKPOINT_NOTICE_TIME = 2.5  # s que se ve "Punto de guardado" al vencer un jefe

# Tienda de mejoras permanentes (definiciones en game/shop_defs.py)
SHOP_ROW_W = 640
SHOP_ROW_H = 70
SHOP_ROW_GAP = 12

# Menú de inicio y pausa
MENU_BUTTON_W = 460  # entra "Continuar (nivel de juego N · jugador N)"
MENU_BUTTON_H = 52
MENU_BUTTON_GAP = 14
# El menú de inicio se apila desde abajo: arriba quedan el sereno y el título
MAIN_MENU_BOTTOM_MARGIN = 135  # px del último botón al borde (entran las ayudas)

# Modo debug (game/debug.py): F1 lo prende fuera de producción
DEBUG_PRODUCTION_HOSTS = ("rpg-survival-game.pages.dev",)
DEBUG_COINS = 500  # monedas que suma el truco G
DEBUG_TIME_SCALES = (1.0, 2.0, 4.0)  # velocidades que recorre el truco T
DEBUG_MAX_START_LEVEL = 100  # nivel de juego de inicio elegible en el menú
DEBUG_START_LEVEL_BIG_STEP = 10  # salto con Shift + flechas

# Habilidades activas (definiciones y balance en game/skill_defs.py)
SKILL_REWARD_CHOICES = 2  # opciones al vencer un jefe: habilidad nueva o mejora de una
SKILL_FLASH_TIME = 0.3  # s que se ven el rayo, la onda de la campana y la explosión
SKILL_ICON = 44  # px del ícono de cada habilidad en el HUD
