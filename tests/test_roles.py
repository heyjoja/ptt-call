"""Roles: the main moderator appoints and revokes moderators (ADR 0010)."""

from ptt_call.roles import Roles

MEMBERS = {"ana", "bob", "cy"}


def make() -> Roles:
    roles = Roles()
    roles.set_main("ana")
    return roles


def test_main_can_appoint_a_connected_member() -> None:
    roles = make()
    assert roles.appoint("ana", "bob", MEMBERS) == [("role", "bob")]
    assert roles.by_user == {"ana": "main", "bob": "moderator"}


def test_participants_cannot_appoint_anyone_not_even_themselves() -> None:
    roles = make()
    assert roles.appoint("bob", "cy", MEMBERS) == [("forbidden", "bob")]
    assert roles.appoint("bob", "bob", MEMBERS) == [("forbidden", "bob")]
    assert roles.by_user == {"ana": "main"}


def test_an_appointed_moderator_cannot_appoint_others() -> None:
    roles = make()
    roles.appoint("ana", "bob", MEMBERS)
    assert roles.appoint("bob", "cy", MEMBERS) == [("forbidden", "bob")]


def test_appoint_ignores_unknown_main_and_existing_moderator() -> None:
    roles = make()
    roles.appoint("ana", "bob", MEMBERS)
    for target in ("zed", "ana", "bob"):
        assert roles.appoint("ana", target, MEMBERS) == []


def test_main_can_revoke_a_moderator() -> None:
    roles = make()
    roles.appoint("ana", "bob", MEMBERS)
    assert roles.revoke("ana", "bob") == [("role", "bob")]
    assert roles.by_user == {"ana": "main"}


def test_revoke_needs_the_main_moderator_and_a_moderator_target() -> None:
    roles = make()
    roles.appoint("ana", "bob", MEMBERS)
    assert roles.revoke("bob", "bob") == [("forbidden", "bob")]
    assert roles.revoke("ana", "ana") == []  # the main moderator cannot be revoked
    assert roles.revoke("ana", "cy") == []  # a participant has nothing to revoke


def test_drop_forgets_the_role() -> None:
    roles = make()
    roles.drop("ana")
    roles.drop("nobody")
    assert roles.by_user == {}


def test_main_and_appointed_moderators_are_moderators_participants_are_not() -> None:
    roles = make()
    roles.appoint("ana", "bob", MEMBERS)
    assert roles.is_moderator("ana") and roles.is_moderator("bob")
    assert not roles.is_moderator("cy") and not roles.is_moderator("nobody")
