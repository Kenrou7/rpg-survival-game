"""Bot de simulación: decisiones, determinismo y objetivos (carta 15)."""

import pytest

from game.bot import (
    PROFILES,
    IdleBot,
    SkilledBot,
    danger_push,
    obstacle_push,
    pick_by_priority,
    wall_push,
)
from game.enemy import Enemy
from game.obstacles import Obstacle, ObstacleMap, empty_map
from game.sim_defs import BOT, BotDef, DifficultyTargets
from game.simulation import RunResult, check_idle, check_skilled, run_bot
from game.state import GameState
from game.validation import DefinitionError
from game.xp import Gem

TARGETS = DifficultyTargets(
    idle_max=4, skilled_median_min=8, skilled_median_max=15, skilled_never=30
)


def result(seed: int, game_level: int) -> RunResult:
    return RunResult(seed=seed, game_level=game_level, time=60, level=1, kills=0, died=True)


def quiet_state() -> GameState:
    """Partida en el centro del mapa, sin enemigos ni gemas."""
    state = GameState(seed=1)
    state.set_obstacles(empty_map(state.map_w, state.map_h))
    state.enemies.clear()
    state.gems.clear()
    return state


def test_pick_by_priority_takes_highest_ranked() -> None:
    assert pick_by_priority(["pickup", "damage", "max_hp"], ["max_hp", "damage"]) == 2


def test_pick_by_priority_unranked_falls_back_to_first() -> None:
    assert pick_by_priority(["pickup", "fire_rate"], ["damage"]) == 0


def test_danger_push_points_away_and_ignores_far_enemies() -> None:
    px, py = danger_push(100, 100, [(150, 100), (100, 900)], radius=200)
    assert px < 0
    assert py == 0


def test_danger_push_with_enemy_on_top_pushes_sideways_almost_full_strength() -> None:
    px, py = danger_push(100, 100, [(100, 100)], radius=200)
    assert px == pytest.approx(1.0, abs=0.01)
    assert py == 0


def test_danger_push_weights_closer_enemies_more() -> None:
    near = danger_push(0, 0, [(10, 0)], radius=100)
    far = danger_push(0, 0, [(90, 0)], radius=100)
    assert abs(near[0]) > abs(far[0])


def test_wall_push_only_near_borders() -> None:
    assert wall_push(2000, 2000, 4000, 4000, margin=400) == (0, 0)
    wx, wy = wall_push(100, 3900, 4000, 4000, margin=400)
    assert wx > 0
    assert wy < 0


def test_skilled_bot_flees_from_nearby_enemy() -> None:
    state = quiet_state()
    p = state.player
    state.enemies.append(Enemy(p.x + 50, p.y, speed=0, radius=10, damage=0))
    mx, my = SkilledBot().steer(state)
    assert mx < 0
    assert my == pytest.approx(0)


def test_skilled_bot_goes_for_gems_when_safe() -> None:
    state = quiet_state()
    p = state.player
    state.gems.append(Gem(p.x, p.y - 300, 1, 6))
    mx, my = SkilledBot().steer(state)
    assert my < 0
    assert mx == pytest.approx(0)


def test_skilled_bot_keeps_away_from_walls() -> None:
    state = quiet_state()
    state.player.x = 50
    mx, _ = SkilledBot().steer(state)
    assert mx > 0


def test_idle_bot_never_moves() -> None:
    state = quiet_state()
    state.enemies.append(Enemy(state.player.x + 20, state.player.y, speed=0, radius=10, damage=0))
    assert IdleBot().steer(state) == (0, 0)


def test_profiles_are_quieto_and_habil() -> None:
    assert set(PROFILES) == {"quieto", "habil"}


@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_run_is_deterministic(profile: str) -> None:
    a = run_bot(PROFILES[profile](), seed=3, max_level=30, max_time=60)
    b = run_bot(PROFILES[profile](), seed=3, max_level=30, max_time=60)
    assert a == b
    assert a.time > 0


def test_skilled_bot_survives_first_minute() -> None:
    r = run_bot(SkilledBot(), seed=0, max_level=30, max_time=60)
    assert not r.died
    assert r.time == pytest.approx(60, abs=0.1)
    assert r.kills > 0
    assert r.game_level > 1


def test_run_stops_at_max_game_level() -> None:
    r = run_bot(SkilledBot(), seed=0, max_level=2, max_time=600)
    assert r.game_level == 2
    assert not r.died and r.time < 600


def test_idle_bot_dies_before_its_target_level() -> None:
    r = run_bot(IdleBot(), seed=0, max_level=TARGETS.idle_max)
    assert r.died
    assert r.game_level < TARGETS.idle_max


def test_check_idle() -> None:
    assert check_idle([result(0, 1), result(1, 3)], TARGETS) == []
    assert check_idle([result(0, 1), result(1, 4)], TARGETS) != []


def test_check_skilled_median_and_cap() -> None:
    ok = [result(0, 8), result(1, 10), result(2, 14)]
    assert check_skilled(ok, TARGETS) == []
    too_easy = [result(0, 18), result(1, 20), result(2, 30)]
    assert len(check_skilled(too_easy, TARGETS)) == 2
    assert check_skilled([result(0, 2)], TARGETS) != []


def test_bot_def_rejects_unknown_upgrade() -> None:
    with pytest.raises(DefinitionError):
        BotDef(
            danger_radius=1,
            wall_margin=1,
            wall_weight=1,
            obstacle_margin=1,
            upgrade_priority=("nope",),
        )


def test_targets_reject_inverted_range() -> None:
    with pytest.raises(DefinitionError):
        DifficultyTargets(idle_max=1, skilled_median_min=10, skilled_median_max=5, skilled_never=20)


def test_idle_bot_follows_configured_priority() -> None:
    first = BOT.upgrade_priority[0]
    offer = [uid for uid in BOT.upgrade_priority[1:3]] + [first]
    assert IdleBot().pick_upgrade(offer) == 2


def test_simulate_script_prints_table_and_median(capsys: pytest.CaptureFixture[str]) -> None:
    from scripts.simulate import main

    assert main(["--profile", "quieto", "--seeds", "2", "--minutes", "1"]) == 0
    out = capsys.readouterr().out
    assert "mediana" in out
    assert len([line for line in out.splitlines() if line.strip().startswith(("0 ", "1 "))]) == 2


def test_simulate_parallel_matches_serial(capsys: pytest.CaptureFixture[str]) -> None:
    from scripts.simulate import main

    args = ["--profile", "habil", "--seeds", "2", "--minutes", "0.5", "--max-level", "3"]
    main(args)
    serial = capsys.readouterr().out
    main([*args, "--jobs", "2"])
    assert capsys.readouterr().out == serial


def test_obstacle_push_points_away_from_nearby_wall() -> None:
    ob = ObstacleMap([Obstacle("wall", ((400, 0, 40, 800),))], 800, 800, 40)
    px, py = obstacle_push(380, 400, ob, 70)
    assert px < 0
    assert py == pytest.approx(0)
    assert obstacle_push(200, 400, ob, 70) == (0.0, 0.0)


def test_skilled_bot_ignores_gem_behind_wall() -> None:
    state = quiet_state()
    p = state.player
    wall = (p.x - 100, p.y - 200, 200, 40)
    state.set_obstacles(ObstacleMap([Obstacle("wall", (wall,))], state.map_w, state.map_h, 40))
    state.gems.append(Gem(p.x, p.y - 300, 1, 6))  # detrás del muro
    state.gems.append(Gem(p.x + 400, p.y, 1, 6))  # más lejos, pero a la vista
    mx, my = SkilledBot().steer(state)
    assert mx > 0
    assert my == pytest.approx(0)


def test_skilled_bot_standing_on_gem_does_not_move() -> None:
    state = quiet_state()
    p = state.player
    state.gems.append(Gem(p.x, p.y, 1, 6))
    assert SkilledBot().steer(state) == (0.0, 0.0)
