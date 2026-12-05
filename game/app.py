"""Loop principal asíncrono (requerido por pygbag)."""

import asyncio

import pygame

from game import config
from game.audio import (
    configure_mixer,
    create_director,
    create_effects,
    music_input,
    play_effects,
)
from game.controls import handle_event
from game.debug import DebugState, current_host, debug_allowed
from game.i18n import detect_language, t
from game.input import direction_from_keys
from game.render import Renderer
from game.save import default_store
from game.state import GameState


async def run(max_frames: int | None = None) -> GameState:
    """Corre el juego. Con max_frames corta después de esa cantidad (tests)."""
    configure_mixer()
    pygame.init()
    try:
        screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        clock = pygame.time.Clock()
        debug = DebugState(allowed=debug_allowed(current_host()))
        state = GameState(store=default_store(), debug=debug, tutorial=True)
        state.apply_language(detect_language())
        # El menú es además la pantalla de "clic para empezar" (pygbag la necesita para el foco)
        state.show_menu()
        renderer = Renderer()
        music = create_director()
        effects = create_effects()
        caption = ""

        while state.running:
            dt = clock.tick(config.FPS) / 1000.0
            for event in pygame.event.get():
                handle_event(state, event)
            move = direction_from_keys(pygame.key.get_pressed())
            state.update(dt, move)
            music.update(dt, music_input(state))
            play_effects(effects, state)
            if caption != (caption := t("game.title")):  # al elegir otro idioma en el menú
                pygame.display.set_caption(caption)
            renderer.draw(screen, state)
            pygame.display.flip()
            await asyncio.sleep(0)
            if max_frames is not None and state.frames >= max_frames:
                break
        return state
    finally:
        pygame.quit()
