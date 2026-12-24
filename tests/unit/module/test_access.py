#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""Who may sign in: the filter of the access group, on OpenLDAP and AD."""

import ldap3
import pytest

from conftest import BASE, BIND_DN, BIND_PASSWORD

SCHEMAS = ["rfc2307", "ad"]
# Written by hand: matches no user, whatever the schema
DENY_ALL = "(&(uid=*)(!(uid=*)))"
NESTED_RULE = "1.2.840.113556.1.4.1941"


def domain(schema, port="389"):
    return {"schema": schema, "base_dn": BASE, "host": "10.0.0.1", "port": port,
            "bind_dn": BIND_DN, "bind_password": BIND_PASSWORD}


@pytest.fixture(params=SCHEMAS)
def schema(request):
    return request.param


@pytest.fixture
def connect(ca, monkeypatch):
    """Call connect(directory) to make the script bind to this fake directory. Returns the Connection calls."""
    calls = []

    def install(directory):
        def fake(*args, **kwargs):
            calls.append((args, kwargs))
            return directory.conn

        monkeypatch.setattr(ca, "Connection", fake)
        return calls

    return install


@pytest.fixture
def clause(ca, make_directory, connect):
    """Call clause(schema, users, groups, name) to get the filter and the directory it was asked from."""
    def get(schema, users, groups, name):
        directory = make_directory(schema, users, groups)
        connect(directory)
        return ca.group_filter(domain(schema), name), directory

    return get


# members


def test_openldap_one_member(clause):
    result, directory = clause("rfc2307", ["alice", "bob"], {"team": {"members": ["alice"]}}, "team")
    assert result == "(|(uid=alice))"
    assert directory.who_matches(result) == ["alice"]


def test_openldap_several_members_sorted(clause):
    groups = {"team": {"members": ["carol", "alice", "bob"]}}
    result, directory = clause("rfc2307", ["alice", "bob", "carol", "dave"], groups, "team")
    assert result == "(|(uid=alice)(uid=bob)(uid=carol))"
    assert directory.who_matches(result) == ["alice", "bob", "carol"]


def test_openldap_only_this_group(clause):
    groups = {"team": {"members": ["alice"]}, "other": {"members": ["bob"]}}
    result, directory = clause("rfc2307", ["alice", "bob"], groups, "team")
    assert directory.who_matches(result) == ["alice"]


def test_ad_one_member(clause):
    result, directory = clause("ad", ["alice", "bob"], {"team": {"members": ["alice"]}}, "team")
    assert result == f"(memberOf:{NESTED_RULE}:=CN=team,OU=Groups,dc=example,dc=org)"
    assert directory.who_matches(result) == ["alice"]


def test_ad_several_members(clause):
    groups = {"team": {"members": ["carol", "alice"]}, "other": {"members": ["bob"]}}
    result, directory = clause("ad", ["alice", "bob", "carol", "dave"], groups, "team")
    assert directory.who_matches(result) == ["alice", "carol"]


def test_ad_nested_groups(clause):
    groups = {
        "all": {"members": ["alice"], "groups": ["sub"]},
        "sub": {"members": ["bob"], "groups": ["deep"]},
        "deep": {"members": ["carol"]},
        "outside": {"members": ["dave"]},
    }
    users = ["alice", "bob", "carol", "dave"]
    result, directory = clause("ad", users, groups, "all")
    assert directory.who_matches(result) == ["alice", "bob", "carol"]
    result, directory = clause("ad", users, groups, "sub")
    assert directory.who_matches(result) == ["bob", "carol"]


def test_ad_nested_rule_is_asked_for_the_group_dn(clause):
    # The mock cannot run the rule itself: the conftest does what AD does, so the filter must hold the rule
    # and the right DN. An AD that gets a plain memberOf would miss the members of the nested groups.
    result, _ = clause("ad", ["alice"], {"team": {"members": ["alice"]}}, "team")
    assert result.startswith(f"(memberOf:{NESTED_RULE}:=")
    assert result.endswith("=CN=team,OU=Groups,dc=example,dc=org)")


# empty and missing group


def test_openldap_empty_group_matches_nobody(clause):
    result, directory = clause("rfc2307", ["alice", "bob"], {"team": {"members": []}}, "team")
    assert result == DENY_ALL
    assert directory.who_matches(result) == []


def test_ad_empty_group_matches_nobody(clause):
    result, directory = clause("ad", ["alice", "bob"], {"team": {"members": []}}, "team")
    assert result is not None
    assert result != ""
    assert directory.who_matches(result) == []


def test_ad_group_of_an_empty_group_matches_nobody(clause):
    groups = {"team": {"members": [], "groups": ["sub"]}, "sub": {"members": []}}
    result, directory = clause("ad", ["alice"], groups, "team")
    assert directory.who_matches(result) == []


@pytest.mark.parametrize("users, groups", [
    (["alice"], {"team": {"members": ["alice"]}}),
    ([], {}),
])
def test_missing_group_matches_nobody(clause, schema, capsys, users, groups):
    result, directory = clause(schema, users, groups, "nope")
    assert result == DENY_ALL
    assert directory.who_matches(result) == []
    assert "Access group nope not found" in capsys.readouterr().err


def test_a_user_with_the_name_of_the_group_is_not_a_group(clause, schema):
    result, _ = clause(schema, ["team"], {}, "team")
    assert result == DENY_ALL


# special characters


GROUPS = {
    "dev*": {"members": ["alice"]},
    "dev": {"members": ["bob"]},
    "d(e)v": {"members": ["carol"]},
    "back\\slash": {"members": ["dave"]},
}
USERS = ["alice", "bob", "carol", "dave"]


@pytest.mark.parametrize("name, expected", [
    ("dev*", ["alice"]),
    ("dev", ["bob"]),
    ("d(e)v", ["carol"]),
    ("back\\slash", ["dave"]),
])
def test_special_characters_in_the_group_name(clause, schema, name, expected):
    result, directory = clause(schema, USERS, GROUPS, name)
    assert directory.who_matches(result) == expected


@pytest.mark.parametrize("name", ["d*", "*", "d(*)v", "(cn=dev)", "dev)(cn=*", "dev\x00"])
def test_group_name_is_not_a_filter(clause, schema, name):
    # A wildcard or a bracket must not reach other groups
    result, directory = clause(schema, USERS, GROUPS, name)
    assert result == DENY_ALL
    assert directory.who_matches(result) == []


def test_group_name_is_escaped_in_the_search(clause, schema):
    _, directory = clause(schema, USERS, GROUPS, "d(e)v*")
    group_class = "group" if schema == "ad" else "posixGroup"
    assert directory.searches[0] == (BASE, f"(&(objectClass={group_class})(cn=d\\28e\\29v\\2a))",
                                     ["cn"] if schema == "ad" else ["memberUid"])


def test_ad_nested_rule_holds_the_escaped_dn(clause):
    result, directory = clause("ad", ["alice"], {"dev (x)*": {"members": ["alice"]}}, "dev (x)*")
    assert result == f"(memberOf:{NESTED_RULE}:=CN=dev \\28x\\29\\2a,OU=Groups,dc=example,dc=org)"
    assert directory.who_matches(result) == ["alice"]


def test_special_characters_in_a_member_name(clause):
    members = ["g)(uid=*", "e\\f", "c(d)", "a*b"]
    result, _ = clause("rfc2307", members, {"team": {"members": members}}, "team")
    assert result == "(|(uid=a\\2ab)(uid=c\\28d\\29)(uid=e\\5cf)(uid=g\\29\\28uid=\\2a))"


def test_special_member_name_matches_only_that_user(clause):
    # The mock of ldap3 mangles a backslash or a bracket-equal pair in a stored value: these have none
    members = ["o'brien", "c(d)", "a*b"]
    result, directory = clause("rfc2307", members + ["alice", "aXb"], {"team": {"members": members}}, "team")
    # The star is a letter: aXb and alice stay out
    assert directory.who_matches(result) == sorted(members)


# searches


def test_openldap_search(clause):
    _, directory = clause("rfc2307", ["alice"], {"team": {"members": ["alice"]}}, "team")
    assert directory.searches == [(BASE, "(&(objectClass=posixGroup)(cn=team))", ["memberUid"])]


def test_ad_searches(clause):
    _, directory = clause("ad", ["alice"], {"team": {"members": ["alice"]}}, "team")
    assert directory.searches == [(BASE, "(&(objectClass=group)(cn=team))", ["cn"])]


@pytest.mark.parametrize("users, groups, name", [
    (["alice"], {"team": {"members": ["alice"]}}, "team"),
    (["alice"], {"team": {"members": []}}, "team"),
    (["alice"], {}, "team"),
])
def test_connection_is_closed(clause, schema, users, groups, name):
    _, directory = clause(schema, users, groups, name)
    assert directory.unbinds == 1


# errors: group_filter returns None


def test_openldap_error_gives_none_and_closes(make_directory, connect, ca, capsys):
    directory = make_directory("rfc2307", ["alice"], {"team": {"members": ["alice"]}})
    directory.fail_at = 1
    connect(directory)
    assert ca.group_filter(domain("rfc2307"), "team") is None
    assert "Cannot read the access group" in capsys.readouterr().err
    assert directory.unbinds == 1


def test_ad_error_gives_none_and_closes(ca, make_directory, connect, capsys):
    # AD makes one search: the DN of the group comes with the answer
    directory = make_directory("ad", ["alice"], {"team": {"members": ["alice"]}})
    directory.fail_at = 1
    connect(directory)
    assert ca.group_filter(domain("ad"), "team") is None
    assert len(directory.searches) == 1
    assert "Cannot read the access group" in capsys.readouterr().err
    assert directory.unbinds == 1


def test_other_error_of_the_library_gives_none(ca, make_directory, connect, monkeypatch, capsys):
    directory = make_directory("ad", ["alice"], {"team": {"members": ["alice"]}})
    connect(directory)

    def broken(*args, **kwargs):
        raise ldap3.core.exceptions.LDAPException("bad answer")

    monkeypatch.setattr(directory.conn, "search", broken)
    assert ca.group_filter(domain("ad"), "team") is None
    assert "Cannot read the access group: bad answer" in capsys.readouterr().err


@pytest.mark.parametrize("error", [
    ldap3.core.exceptions.LDAPBindError("invalidCredentials"),
    ldap3.core.exceptions.LDAPSocketOpenError("connection refused"),
    ValueError("bad port"),
])
def test_bind_failure_gives_none(ca, monkeypatch, capsys, schema, error):
    def refuse(*args, **kwargs):
        raise error

    monkeypatch.setattr(ca, "Connection", refuse)
    assert ca.group_filter(domain(schema), "team") is None
    assert f"Cannot bind to the user domain: {error}" in capsys.readouterr().err


def test_bad_port_gives_none(ca, monkeypatch, capsys):
    monkeypatch.setattr(ca, "Connection", lambda *args, **kwargs: pytest.fail("no connection for a bad port"))
    assert ca.group_filter(domain("rfc2307", port="not-a-port"), "team") is None
    assert "Cannot bind to the user domain" in capsys.readouterr().err


# the real arguments of the connection


def test_connection_arguments(ca, make_directory, connect):
    directory = make_directory("rfc2307", ["alice"], {"team": {"members": ["alice"]}})
    calls = connect(directory)
    ca.group_filter(domain("rfc2307", port="20001"), "team")
    (args, kwargs), = calls
    server, user, password = args
    assert (server.host, server.port, server.connect_timeout) == ("10.0.0.1", 20001, 5)
    assert (user, password) == (BIND_DN, BIND_PASSWORD)
    # auto_bind makes a wrong password fail at the bind, not later as an empty answer
    assert kwargs["auto_bind"] is True
    assert kwargs["receive_timeout"] == 10
