"""Dibujado: lee el estado y pinta la pantalla. No modifica el estado.

Todo lo que se ve está pre-renderizado al crear el `Renderer` (sprites, tiles de
suelo, luz del farol; los obstáculos, la primera vez que entran en pantalla);
por frame solo se blitea. Orden de capas: suelo → obstáculos → charcos de fuego → enemigos → luz
(oscurece lo lejano) → botín, chispas, jugador y efectos de habilidades, que se
dibujan después de la luz para verse siempre (ver docs/estetica.md).
"""

import math
from collections.abc import Iterable, Iterator

import pygame

from game import config
from game import palette as pal
from game.affix_defs import AFFIX_DEFS
from game.art_items import sereno
from game.art_obstacles import obstacle_surface
from game.art_world import ground_tile, hurt_vignette, light_map
from game.boss_defs import BOSS_KIND
from game.i18n import t
from game.menu import Screen
from game.obstacles import Obstacle, ObstacleMap
from game.render_boss import draw_boss_intro, hazard_sprites
from game.render_debug import draw_debug
from game.render_hud import draw_checkpoint_notice, draw_hud
from game.render_level_break import draw_level_break
from game.render_menus import (
    Fonts,
    draw_confirm_new,
    draw_game_over,
    draw_main_menu,
    draw_panel,
    draw_pause,
)
from game.render_shop import draw_shop
from game.render_skills import SkillFxRenderer, draw_skill_hud, draw_welcome
from game.render_tutorial import draw_tutorial
from game.scene import light_layout, visible_tiles
from game.skill_reward import OfferKind
from game.sprites import Sprite, SpriteBank
from game.state import GameState
from game.ui import upgrade_card_rects

MENU_HERO_RADIUS = 34  # el sereno grande del menú de inicio
AFFIX_RING_START = 1.3  # radio del primer anillo de élite, en radios del enemigo
AFFIX_RING_GAP = 5  # px entre anillos de un élite con varios afijos

Blits = list[tuple[pygame.Surface, tuple[int, int]]]


def _overlay(size: tuple[int, int], color: pal.ColorA) -> pygame.Surface:
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    return surf


def sprite_blits(placed: Iterable[tuple[Sprite, float, float, bool]], w: int, h: int) -> Blits:
    """(imagen, esquina) de cada sprite centrado en (x, y) que toca la pantalla de w×h.

    Recibe (sprite, x, y, parpadeo) ya en coordenadas de pantalla. Es el bucle
    más caliente del dibujado (cientos por frame): sin llamadas de más adentro.
    """
    out: Blits = []
    append = out.append
    for sprite, x, y, flash in placed:
        hw, hh = sprite.half_w, sprite.half_h
        if -hw <= x <= w + hw and -hh <= y <= h + hh:
            append((sprite.flash if flash else sprite.image, (round(x) - hw, round(y) - hh)))
    return out


class Renderer:
    def __init__(self) -> None:
        size = (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        self.font = pygame.font.Font(None, config.FONT_SIZE)
        self.big_font = pygame.font.Font(None, 96)
        self.mid_font = pygame.font.Font(None, 40)
        self.fonts = Fonts(self.font, self.mid_font, self.big_font)
        self.overlay = _overlay(size, pal.OVERLAY)
        self.choice_overlay = _overlay(size, pal.CHOICE_OVERLAY)
        self.sprites = SpriteBank()
        has_display = pygame.display.get_surface() is not None
        self.tiles = [
            ground_tile(config.GROUND_TILE, seed) for seed in range(config.GROUND_VARIANTS)
        ]
        self.light = light_map(size, config.LIGHT_RADIUS, config.LIGHT_FALLOFF)
        self.hurt = hurt_vignette(size, pal.HURT_VIGNETTE, config.HURT_VIGNETTE_INNER)
        if has_display:
            self.tiles = [t.convert() for t in self.tiles]
            self.light = self.light.convert()
            self.hurt = self.hurt.convert_alpha()
        self.backdrop = self._menu_backdrop(size)
        # Imágenes de los obstáculos de la partida actual, armadas la primera vez que se ven.
        self._obstacle_map: ObstacleMap | None = None
        self._obstacle_art: dict[Obstacle, pygame.Surface] = {}
        self.hero = sereno(MENU_HERO_RADIUS)
        self.skill_fx = SkillFxRenderer()

    def _menu_backdrop(self, size: tuple[int, int]) -> pygame.Surface:
        """Fondo fijo de menús: el mismo suelo bajo la luz del farol, armado una vez."""
        surf = pygame.Surface(size)
        tile = config.GROUND_TILE
        for tl in visible_tiles(0, 0, size, size, tile, config.GROUND_VARIANTS):
            surf.blit(self.tiles[tl.variant], tl.dest)
        surf.blit(self.light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(self.overlay, (0, 0))
        return surf

    def draw(self, screen: pygame.Surface, state: GameState) -> None:
        self._draw_screen(screen, state)
        step = state.tutorial_step
        if step is not None:  # arriba de todo: la pausa, la elección y la tienda
            draw_tutorial(screen, state, step, (self.mid_font, self.font))
        if state.debug.active:
            draw_debug(screen, state.debug, self.font)

    def _draw_screen(self, screen: pygame.Surface, state: GameState) -> None:
        if state.screen is Screen.MENU:
            screen.blit(self.backdrop, (0, 0))
            draw_main_menu(screen, state, self.fonts, self.hero)
            return
        if state.screen is Screen.SHOP:
            screen.blit(self.backdrop, (0, 0))
            draw_shop(screen, state, self.big_font, self.font)
            return
        if state.screen is Screen.CONFIRM_NEW:
            screen.blit(self.backdrop, (0, 0))
            draw_confirm_new(screen, state, self.fonts)
            return
        self._draw_world(screen, state)
        self._draw_hurt(screen, state)
        draw_hud(screen, state, self.font, self.sprites.coin(config.COIN_RADIUS).image)
        draw_skill_hud(screen, state.skills, self.font)
        self._draw_notices(screen, state)
        if state.game_over:
            screen.blit(self.overlay, (0, 0))
            draw_game_over(screen, state, self.fonts)
        elif state.choosing:  # se elige desde la pausa: va antes que ella
            self._draw_upgrade_choice(screen, state)
        elif state.paused:
            screen.blit(self.overlay, (0, 0))
            draw_pause(screen, state, self.fonts)
        elif state.welcoming:
            screen.blit(self.choice_overlay, (0, 0))
            draw_welcome(screen, state, self.fonts)

    def _draw_notices(self, screen: pygame.Surface, state: GameState) -> None:
        """Avisos sobre el mundo: jefe, corte de nivel y punto de guardado."""
        if state.boss_fight is not None:
            draw_boss_intro(screen, state.boss_fight, self.mid_font)
        if state.level_break.active:
            draw_level_break(screen, state.level_break, self.big_font)
        if state.checkpoint_notice > 0:
            draw_checkpoint_notice(screen, self.mid_font)

    def _draw_world(self, screen: pygame.Surface, state: GameState) -> None:
        self._draw_ground(screen, state)
        self._draw_obstacles(screen, state)
        self.skill_fx.draw_ground(screen, state.skill_field, (state.camera.x, state.camera.y))
        self._draw_enemies(screen, state)
        self._draw_light(screen, state)
        self._draw_loot(screen, state)
        self._draw_projectiles(screen, state)
        self._draw_player(screen, state)
        self.skill_fx.draw(screen, state.skill_field, (state.camera.x, state.camera.y))
        self._draw_enemy_attacks(screen, state)

    def _draw_hurt(self, screen: pygame.Surface, state: GameState) -> None:
        """Viñeta roja al recibir daño: la superficie ya armada, solo cambia su opacidad."""
        alpha = state.hurt.alpha
        if alpha > 0:
            self.hurt.set_alpha(alpha)
            screen.blit(self.hurt, (0, 0))

    def _draw_ground(self, screen: pygame.Surface, state: GameState) -> None:
        cam = state.camera
        size = screen.get_size()
        map_rect = pygame.Rect(-math.floor(cam.x), -math.floor(cam.y), state.map_w, state.map_h)
        if not map_rect.contains(screen.get_rect()):
            screen.fill(pal.NIGHT)
        tiles = visible_tiles(
            cam.x,
            cam.y,
            size,
            (state.map_w, state.map_h),
            config.GROUND_TILE,
            config.GROUND_VARIANTS,
        )
        for tl in tiles:
            screen.blit(self.tiles[tl.variant], tl.dest, (0, 0, *tl.size))
        pygame.draw.rect(screen, pal.MAP_BORDER, map_rect, 6)

    def _draw_obstacles(self, screen: pygame.Surface, state: GameState) -> None:
        if state.obstacles is not self._obstacle_map:  # partida nueva: otro mapa
            self._obstacle_map = state.obstacles
            self._obstacle_art.clear()
        cam = state.camera
        art = self._obstacle_art
        for ob in state.obstacles.visible(cam.x, cam.y, *screen.get_size()):
            surf = art.get(ob)
            if surf is None:
                surf = art[ob] = obstacle_surface(ob)
            bx, by, _, _ = ob.bounds
            screen.blit(surf, (round(bx - cam.x), round(by - cam.y)))

    def _draw_light(self, screen: pygame.Surface, state: GameState) -> None:
        center = state.camera.world_to_screen(state.player.x, state.player.y)
        dest, strips = light_layout(center, screen.get_size(), self.light.get_size())
        screen.blit(self.light, dest, special_flags=pygame.BLEND_RGB_MULT)
        for strip in strips:
            screen.fill(pal.FOG, strip, special_flags=pygame.BLEND_RGB_MULT)

    def _draw_enemies(self, screen: pygame.Surface, state: GameState) -> None:
        cx, cy = state.camera.x, state.camera.y
        sprites = self.sprites.enemies
        fight = state.boss_fight
        if fight is not None:
            sprites = {**sprites, BOSS_KIND: self.sprites.boss(fight.spec)}
        placed = ((sprites[e.kind], e.x - cx, e.y - cy, e.flash > 0) for e in state.enemies)
        size = screen.get_size()
        screen.fblits(sprite_blits(placed, *size) + sprite_blits(self._affix_rings(state), *size))

    def _affix_rings(self, state: GameState) -> Iterator[tuple[Sprite, float, float, bool]]:
        """Un anillo del color de cada afijo alrededor de cada élite: se ven de un vistazo."""
        cx, cy = state.camera.x, state.camera.y
        bank = self.sprites
        for e in state.enemies:
            for i, affix in enumerate(e.affixes):
                radius = round(e.radius * AFFIX_RING_START) + i * AFFIX_RING_GAP
                yield bank.affix_ring(radius, AFFIX_DEFS[affix].color), e.x - cx, e.y - cy, False

    def _draw_loot(self, screen: pygame.Surface, state: GameState) -> None:
        cx, cy = state.camera.x, state.camera.y
        bank = self.sprites
        gems = ((bank.gem(g.radius, g.value > 1), g.x - cx, g.y - cy, False) for g in state.gems)
        coins = ((bank.coin(c.radius), c.x - cx, c.y - cy, False) for c in state.coins)
        size = screen.get_size()
        screen.fblits(sprite_blits(gems, *size) + sprite_blits(coins, *size))

    def _draw_projectiles(self, screen: pygame.Surface, state: GameState) -> None:
        cx, cy = state.camera.x, state.camera.y
        bank = self.sprites
        placed = ((bank.projectile(p.radius), p.x - cx, p.y - cy, False) for p in state.projectiles)
        screen.fblits(sprite_blits(placed, *screen.get_size()))

    def _draw_enemy_attacks(self, screen: pygame.Surface, state: GameState) -> None:
        """Avisos y proyectiles enemigos, después de la luz: se ven siempre (docs/estetica.md)."""
        cx, cy = state.camera.x, state.camera.y
        bank = self.sprites
        warnings = (
            (bank.attack_warning(e.radius), e.x - cx, e.y - cy, False)
            for e in state.enemies
            if e.windup > 0
        )
        bolts = (
            (bank.enemy_projectile(p.radius), p.x - cx, p.y - cy, False)
            for p in state.enemy_projectiles
        )
        fight = state.boss_fight
        hazards = hazard_sprites(fight.hazards if fight else (), bank, cx, cy)
        blasts = (
            (bank.hazard(b.radius, True, b.warning), b.x - cx, b.y - cy, False)
            for b in state.horde.blasts
        )
        size = screen.get_size()
        blits = sprite_blits(hazards, *size) + sprite_blits(blasts, *size)
        blits += sprite_blits(warnings, *size)
        screen.fblits(blits + sprite_blits(bolts, *size))

    def _draw_player(self, screen: pygame.Surface, state: GameState) -> None:
        p = state.player
        px, py = state.camera.world_to_screen(p.x, p.y)
        # Parpadeo mientras está invulnerable
        hit = p.invulnerable_for > 0 and int(p.invulnerable_for * 20) % 2 == 0
        sprite = self.sprites.player
        screen.blit(sprite.flash if hit else sprite.image, sprite.topleft(px, py))

    def _draw_upgrade_choice(self, screen: pygame.Surface, state: GameState) -> None:
        choices = state.active_offer
        offer = choices.offer
        if offer is None:
            return
        screen.blit(self.choice_overlay, (0, 0))
        w, h = screen.get_size()
        title_text, hint_text = offer_texts(state)
        title = self.big_font.render(title_text, True, pal.ACCENT)
        screen.blit(title, title.get_rect(center=(w // 2, h // 2 - 150)))
        hint = self.font.render(hint_text, True, pal.TEXT)
        screen.blit(hint, hint.get_rect(center=(w // 2, h // 2 - 95)))

        for i, (uid, rect) in enumerate(
            zip(offer, upgrade_card_rects(w, h, len(offer)), strict=True)
        ):
            card = choices.card(uid)
            draw_panel(screen, rect, i == choices.selected)
            lines = [
                (self.font, f"[{i + 1}]"),
                (self.mid_font, card.title),
                (self.font, card.description),
                (self.font, card.level),
            ]
            y = rect.y + 22
            for font, text in lines:
                surf = font.render(text, True, pal.TEXT)
                screen.blit(surf, surf.get_rect(midtop=(rect.centerx, y)))
                y += surf.get_height() + 14


def offer_texts(state: GameState) -> tuple[str, str]:
    """Título y ayuda de la oferta en pantalla (jefe, mejora de nivel o subida de habilidad)."""
    reward = state.skill_reward
    if reward.choosing:
        if reward.kind is OfferKind.LEVEL:
            return t("skill_level_up.title"), t("skill_level_up.hint")
        return t("boss_reward.title"), t("boss_reward.hint")
    return t("level_up.title", count=state.pending_count), t("level_up.hint")
