"""Signals: each person's signal as the room sees it, from one bit and from silence (ADR 0032)."""

from ptt_call.signals import BAD, GOOD, MEDIUM, Signals


def make(slack: dict[str, float] | None = None) -> Signals:
    signals = Signals(slack if slack is not None else {})
    signals.beat = 5.0
    return signals


def test_a_good_bit_that_keeps_being_confirmed_is_green() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    assert signals.level("ana", 0) == GOOD and signals.level("ana", 7.4) == GOOD


def test_a_bad_bit_is_red_straight_away() -> None:
    signals = make()
    signals.note("ana", 0, 0)
    assert signals.level("ana", 0) == BAD


def test_silence_makes_it_medium_after_one_late_heartbeat_and_bad_after_two() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    assert signals.level("ana", 7.49) == GOOD  # 1.5 heartbeats of silence
    assert signals.level("ana", 7.5) == MEDIUM
    assert signals.level("ana", 12.49) == MEDIUM
    assert signals.level("ana", 12.5) == BAD  # 2.5 heartbeats


def test_a_heartbeat_without_a_new_bit_keeps_the_last_bit_and_resets_the_silence() -> (
    None
):
    signals = make()
    signals.note("ana", 1, 0)
    signals.heard("ana", 10)
    assert signals.level("ana", 10) == GOOD
    signals.note("bob", 0, 0)
    signals.heard("bob", 10)
    assert signals.level("bob", 10) == BAD  # still the bad bit it reported


def test_nothing_is_shown_until_a_bit_arrives_but_silence_still_counts() -> None:
    signals = make()
    signals.heard("ana", 0)
    assert signals.level("ana", 3) is None
    assert signals.level("ana", 7.5) == MEDIUM and signals.level("ana", 12.5) == BAD


def test_a_slow_link_is_given_extra_time_before_it_looks_silent() -> None:
    signals = make({"ana": 4.0})  # a 2 s round trip earns 4 s of patience
    signals.note("ana", 1, 0)
    assert signals.level("ana", 11.4) == GOOD
    assert signals.level("ana", 11.5) == MEDIUM and signals.level("ana", 16.5) == BAD


def test_the_levels_list_only_people_with_something_to_show() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    signals.heard("bob", 0)
    assert signals.levels(1) == {"ana": GOOD}


def test_each_change_is_announced_once_and_a_steady_link_is_announced_never_again() -> (
    None
):
    signals = make()
    signals.note("ana", 1, 0)
    assert signals.changes(0) == {"ana": GOOD}
    for beat in range(1, 721):  # an hour of heartbeats every 5 s
        signals.heard("ana", beat * 5)
        assert signals.changes(beat * 5 + 0.5) == {}


def test_going_quiet_is_announced_twice_and_coming_back_once() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    signals.changes(0)
    assert signals.changes(7.5) == {"ana": MEDIUM}
    assert signals.changes(8) == {} and signals.changes(12.4) == {}
    assert signals.changes(12.5) == {"ana": BAD}
    assert signals.changes(60) == {}
    signals.heard("ana", 61)
    assert signals.changes(61) == {"ana": GOOD}


def test_a_changed_bit_is_announced_and_the_same_bit_again_is_not() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    signals.changes(0)
    signals.note("ana", 1, 1)
    assert signals.changes(1) == {}
    signals.note("ana", 0, 2)
    assert signals.changes(2) == {"ana": BAD}


def test_forgetting_someone_drops_everything_about_them() -> None:
    signals = make()
    signals.note("ana", 1, 0)
    signals.changes(0)
    signals.forget("ana")
    assert signals.levels(100) == {} and signals.changes(100) == {}
