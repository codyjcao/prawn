#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.discord.repositories import LFGTracker


def make_tracker_with_post(
    message_id=999, game="Valorant", players=2, note=None, channel_id=555
) -> LFGTracker:
    tracker = LFGTracker()
    tracker.create(message_id, game, players, note, channel_id)
    return tracker


def test_react_on_untracked_message_returns_none():
    tracker = LFGTracker()

    assert tracker.react(999, 111) is None


def test_react_below_threshold_returns_none():
    tracker = make_tracker_with_post(players=2)

    assert tracker.react(999, 111) is None


def test_react_at_threshold_returns_party():
    tracker = make_tracker_with_post(game="Valorant", players=2)
    tracker.react(999, 111)

    party = tracker.react(999, 222)

    assert party is not None
    assert party.channel_id == 555
    assert party.game == "Valorant"
    assert sorted(party.participants) == [111, 222]


def test_react_after_party_formed_is_untracked():
    tracker = make_tracker_with_post(players=2)
    tracker.react(999, 111)
    tracker.react(999, 222)

    assert tracker.react(999, 333) is None


def test_react_selects_players_count_participants_on_overflow():
    tracker = make_tracker_with_post(players=2)
    tracker.react(999, 111)

    party = tracker.react(999, 222)

    assert party is not None
    assert len(party.participants) == 2


def test_expire_on_untracked_message_returns_none():
    tracker = LFGTracker()

    assert tracker.expire(999) is None


def test_expire_on_tracked_message_returns_party_with_current_participants():
    tracker = make_tracker_with_post(game="Valorant", players=5)
    tracker.react(999, 111)

    party = tracker.expire(999)

    assert party is not None
    assert party.channel_id == 555
    assert party.game == "Valorant"
    assert tuple(party.participants) == (111,)


def test_expire_clears_tracked_state():
    tracker = make_tracker_with_post(players=5)
    tracker.react(999, 111)
    tracker.expire(999)

    # further reactions to an expired message are untracked
    assert tracker.react(999, 222) is None
    assert tracker.expire(999) is None


def test_independent_messages_are_tracked_separately():
    tracker = LFGTracker()
    tracker.create(1, "Valorant", 1, None, 100)
    tracker.create(2, "Chess", 1, None, 200)

    party = tracker.react(1, 111)

    assert party is not None
    assert party.channel_id == 100
    assert party.game == "Valorant"
    # the second post is unaffected
    assert tracker.expire(2) is not None
