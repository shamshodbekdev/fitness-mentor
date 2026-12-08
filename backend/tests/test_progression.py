from app.services.progression import ExerciseRef, LockReason, State, evaluate

TREE = [
    [[ExerciseRef(1, True), ExerciseRef(2), ExerciseRef(3)], [ExerciseRef(4), ExerciseRef(5)]],
    [[ExerciseRef(6), ExerciseRef(7)]],
]


def states(ev, w, d):  # type: ignore[no-untyped-def]
    return [(e.state, e.lock) for e in ev.weeks[w].days[d].exercises]


def test_free_user_only_free_exercise_playable() -> None:
    ev = evaluate(TREE, set(), paid=False)
    assert states(ev, 0, 0) == [
        (State.CURRENT, None),
        (State.LOCKED, LockReason.PAYWALL),
        (State.LOCKED, LockReason.PAYWALL),
    ]
    assert ev.weeks[0].open and ev.weeks[0].days[0].open
    assert not ev.weeks[0].days[1].open
    assert not ev.weeks[1].open and ev.weeks[1].lock is LockReason.PAYWALL


def test_free_user_completed_free_exercise() -> None:
    ev = evaluate(TREE, {1}, paid=False)
    assert ev.weeks[0].days[0].exercises[0].state is State.DONE
    assert ev.done == 1 and ev.total == 7


def test_paid_sequential_unlock_within_day() -> None:
    ev = evaluate(TREE, {1}, paid=True)
    assert states(ev, 0, 0) == [
        (State.DONE, None),
        (State.CURRENT, None),
        (State.LOCKED, LockReason.SEQUENCE),
    ]
    # every day of an open week is open, each with its own current exercise
    assert states(ev, 0, 1)[0] == (State.CURRENT, None)


def test_paid_next_week_locked_until_previous_complete() -> None:
    ev = evaluate(TREE, {1, 2, 3, 4}, paid=True)
    assert not ev.weeks[1].open
    assert ev.weeks[1].lock is LockReason.WEEK
    assert states(ev, 1, 0)[0] == (State.LOCKED, LockReason.WEEK)
    ev = evaluate(TREE, {1, 2, 3, 4, 5}, paid=True)
    assert ev.weeks[0].complete and ev.weeks[1].open
    assert states(ev, 1, 0)[0] == (State.CURRENT, None)


def test_find_and_totals() -> None:
    ev = evaluate(TREE, {1, 2}, paid=True)
    found = ev.find(2)
    assert found is not None and found[2].state is State.DONE
    assert ev.find(999) is None
    assert ev.weeks[0].done == 2 and ev.weeks[0].total == 5
    assert ev.weeks[0].days[0].done == 2 and not ev.weeks[0].days[0].complete


def test_completed_exercises_stay_done_in_locked_week() -> None:
    ev = evaluate(TREE, {6}, paid=True)
    assert ev.weeks[1].days[0].exercises[0].state is State.DONE
    assert ev.weeks[1].days[0].exercises[1].lock is LockReason.WEEK
