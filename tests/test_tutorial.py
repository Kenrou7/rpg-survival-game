"""Tutorial: cada paso una sola vez, en orden, salteable y guardado (carta 52)."""

import json

import pytest

from game.save import MemoryStorage, SaveData, SaveStore, dump, parse
from game.tutorial import Tutorial, TutorialProgress, any_near
from game.tutorial_defs import TUTORIAL_STEPS, Action, Trigger, TutorialStep, validate
from game.validation import DefinitionError

STEPS = {s.id: s for s in TUTORIAL_STEPS}


def complete(tut: Tutorial) -> None:
    """Cierra el cartel actual como lo haría el jugador: Enter o la acción que pide."""
    step = tut.current
    assert step is not None
    assert tut.perform(step.action) if step.action else tut.advance()


def chain(step: TutorialStep) -> list[TutorialStep]:
    """El paso y los anteriores que lo traen solo (NEXT), desde el que tiene un evento."""
    steps = [step]
    while steps[0].trigger is Trigger.NEXT:
        assert steps[0].after is not None
        steps.insert(0, STEPS[steps[0].after])
    return steps


def every_trigger(tut: Tutorial) -> None:
    for trigger in Trigger:
        tut.notify(trigger)


@pytest.mark.parametrize("step", TUTORIAL_STEPS, ids=lambda s: s.id)
def test_each_step_shows_on_its_event_and_only_once(step):
    path = chain(step)
    others = tuple(s.id for s in TUTORIAL_STEPS if s not in path)
    tut = Tutorial(TutorialProgress(seen=others))
    assert tut.current is None
    tut.notify(path[0].trigger)
    for previous in path[:-1]:
        assert tut.current is previous
        complete(tut)
    assert tut.current is step
    complete(tut)
    assert tut.finished and tut.progress.seen == tuple(s.id for s in TUTORIAL_STEPS)
    every_trigger(tut)
    assert tut.current is None and not tut.queue


def test_a_step_waits_for_the_one_before_it():
    tut = Tutorial(TutorialProgress())
    tut.notify(Trigger.ENEMY_NEAR)  # todavía no se presentó al jugador
    assert tut.current is None
    tut.notify(Trigger.START)
    assert tut.current is STEPS["you"]
    tut.notify(Trigger.GEM_COLLECTED)  # sin haber visto la gema
    assert not tut.queue


def test_events_while_a_card_is_open_queue_up_in_order():
    tut = Tutorial(TutorialProgress(seen=("you",)))
    tut.notify(Trigger.COIN_DROPPED)
    tut.notify(Trigger.GEM_DROPPED)
    assert tut.current is STEPS["coin"] and tut.queue == [STEPS["gem"]]
    complete(tut)  # lo que sigue solo va primero: continúa lo que estaba leyendo
    assert tut.current is STEPS["coin_pause"] and tut.queue == [STEPS["gem"]]


def test_enter_does_not_close_a_step_that_asks_for_an_action():
    tut = Tutorial(TutorialProgress(seen=("you",)))
    tut.notify(Trigger.LEVEL_UP)
    assert tut.current is STEPS["level_up"]
    assert not tut.advance()
    assert not tut.perform(Action.OPEN_SHOP)
    assert tut.perform(Action.PAUSE)
    assert tut.current is STEPS["open_upgrades"]


def test_skip_ends_the_whole_tutorial():
    tut = Tutorial(TutorialProgress())
    tut.notify(Trigger.START)
    tut.skip()
    assert tut.current is None and tut.finished and tut.progress.skipped
    every_trigger(tut)
    assert tut.current is None


def test_disabled_tutorial_never_shows():
    tut = Tutorial(TutorialProgress(), enabled=False)
    every_trigger(tut)
    assert tut.current is None and not tut.waits_for(Trigger.START)


def test_reset_starts_over_after_skipping():
    tut = Tutorial(TutorialProgress(seen=("you", "gem"), skipped=True))
    tut.reset()
    assert not tut.finished and tut.progress == TutorialProgress()
    tut.notify(Trigger.START)
    assert tut.current is STEPS["you"]


def test_progress_keeps_step_order_and_drops_unknown_steps():
    tut = Tutorial(TutorialProgress(seen=("gem", "old_step", "you")))
    assert tut.progress == TutorialProgress(seen=("you", "gem"))


def test_waits_for_only_lists_events_that_would_show_something():
    tut = Tutorial(TutorialProgress())
    assert tut.waits_for(Trigger.START) and not tut.waits_for(Trigger.ENEMY_NEAR)
    tut.notify(Trigger.START)
    complete(tut)
    assert tut.waits_for(Trigger.ENEMY_NEAR) and not tut.waits_for(Trigger.START)


class Dot:
    def __init__(self, x: float, y: float) -> None:
        self.x, self.y = x, y


def test_any_near():
    center = Dot(0, 0)
    assert any_near(center, [Dot(500, 0), Dot(0, 99)], 100)
    assert not any_near(center, [Dot(100, 0)], 100)
    assert not any_near(center, [], 100)


# --- Definiciones -------------------------------------------------------------------


def test_steps_must_follow_an_earlier_step():
    late = TutorialStep("a", "tutorial.you", Trigger.START, after="b")
    with pytest.raises(DefinitionError, match="anterior"):
        validate((late, TutorialStep("b", "tutorial.you", Trigger.START)))


def test_steps_need_translated_texts():
    with pytest.raises(DefinitionError, match="faltan textos"):
        validate((TutorialStep("a", "tutorial.nope", Trigger.START),))


def test_next_step_needs_a_previous_one():
    with pytest.raises(DefinitionError, match="NEXT"):
        TutorialStep("a", "tutorial.you", Trigger.NEXT)


# --- Guardado ---------------------------------------------------------------------


def test_tutorial_progress_round_trips_through_the_save():
    data = SaveData(coins=3, tutorial=TutorialProgress(seen=("you", "enemy"), skipped=True))
    assert parse(dump(data)) == data


def test_v5_save_migrates_with_the_tutorial_unseen():
    v5 = json.loads(dump(SaveData(coins=12, language="en")))
    v5["version"] = 5
    del v5["tutorial"]
    data = parse(json.dumps(v5))
    assert data.tutorial == TutorialProgress() and data.coins == 12 and data.language == "en"


@pytest.mark.parametrize(
    "tutorial",
    [{"seen": "you", "skipped": False}, {"seen": [1], "skipped": False}, {"skipped": "yes"}, 3],
)
def test_corrupt_tutorial_is_dropped_and_the_profile_kept(tutorial):
    raw = json.loads(dump(SaveData(coins=7)))
    raw["tutorial"] = tutorial
    data = SaveStore(MemoryStorage(json.dumps(raw))).load()
    assert data.tutorial == TutorialProgress() and data.coins == 7
