"""Pure unlock rules for the workout program (no I/O; exhaustively unit-tested).

Rules
-----
Paid users:
  * week 1 is open; week N opens when every exercise in week N-1 is done;
  * inside an open week every day is open; exercises inside a day unlock sequentially:
    the first not-done exercise is ``current``, later ones are ``locked`` (reason ``sequence``).
Free users:
  * only exercises flagged ``is_free`` are playable; everything else is ``locked`` (``paywall``);
  * a week/day is shown as open only if it contains a free exercise.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum


class State(StrEnum):
    DONE = "done"
    CURRENT = "current"
    LOCKED = "locked"


class LockReason(StrEnum):
    PAYWALL = "paywall"
    SEQUENCE = "sequence"
    WEEK = "week"


@dataclass(frozen=True, slots=True)
class ExerciseRef:
    id: int
    is_free: bool = False


@dataclass(slots=True)
class ExerciseEval:
    id: int
    state: State
    lock: LockReason | None = None

    @property
    def playable(self) -> bool:
        return self.state is not State.LOCKED


@dataclass(slots=True)
class DayEval:
    open: bool
    lock: LockReason | None
    done: int
    total: int
    exercises: list[ExerciseEval] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.total > 0 and self.done == self.total


@dataclass(slots=True)
class WeekEval:
    open: bool
    lock: LockReason | None
    done: int
    total: int
    days: list[DayEval] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.total > 0 and self.done == self.total


@dataclass(slots=True)
class ProgramEval:
    weeks: list[WeekEval]

    def find(self, exercise_id: int) -> tuple[int, int, ExerciseEval] | None:
        for wi, w in enumerate(self.weeks):
            for di, d in enumerate(w.days):
                for e in d.exercises:
                    if e.id == exercise_id:
                        return wi, di, e
        return None

    @property
    def done(self) -> int:
        return sum(w.done for w in self.weeks)

    @property
    def total(self) -> int:
        return sum(w.total for w in self.weeks)


Tree = Sequence[Sequence[Sequence[ExerciseRef]]]  # weeks → days → exercises (ordered)


def _eval_day_paid(exercises: Sequence[ExerciseRef], completed: set[int]) -> DayEval:
    out: list[ExerciseEval] = []
    current_assigned = False
    for ex in exercises:
        if ex.id in completed:
            out.append(ExerciseEval(ex.id, State.DONE))
        elif not current_assigned:
            out.append(ExerciseEval(ex.id, State.CURRENT))
            current_assigned = True
        else:
            out.append(ExerciseEval(ex.id, State.LOCKED, LockReason.SEQUENCE))
    done = sum(1 for e in out if e.state is State.DONE)
    return DayEval(True, None, done, len(out), out)


def _eval_day_free(exercises: Sequence[ExerciseRef], completed: set[int]) -> DayEval:
    out: list[ExerciseEval] = []
    for ex in exercises:
        if ex.is_free:
            out.append(ExerciseEval(ex.id, State.DONE if ex.id in completed else State.CURRENT))
        else:
            out.append(ExerciseEval(ex.id, State.LOCKED, LockReason.PAYWALL))
    has_free = any(ex.is_free for ex in exercises)
    done = sum(1 for e in out if e.state is State.DONE)
    return DayEval(has_free, None if has_free else LockReason.PAYWALL, done, len(out), out)


def evaluate(tree: Tree, completed: set[int], *, paid: bool) -> ProgramEval:
    weeks: list[WeekEval] = []
    previous_complete = True
    for week in tree:
        if paid:
            if previous_complete:
                days = [_eval_day_paid(d, completed) for d in week]
                w = WeekEval(True, None, 0, 0, days)
            else:
                days = [
                    DayEval(
                        False,
                        LockReason.WEEK,
                        sum(1 for e in d if e.id in completed),
                        len(d),
                        [
                            ExerciseEval(
                                e.id,
                                State.DONE if e.id in completed else State.LOCKED,
                                None if e.id in completed else LockReason.WEEK,
                            )
                            for e in d
                        ],
                    )
                    for d in week
                ]
                w = WeekEval(False, LockReason.WEEK, 0, 0, days)
        else:
            days = [_eval_day_free(d, completed) for d in week]
            any_open = any(d.open for d in days)
            w = WeekEval(any_open, None if any_open else LockReason.PAYWALL, 0, 0, days)
        w.done = sum(d.done for d in w.days)
        w.total = sum(d.total for d in w.days)
        previous_complete = w.complete
        weeks.append(w)
    return ProgramEval(weeks)
