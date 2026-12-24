#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A second run, the restarts, and the files with a secret."""

import os
import stat
import subprocess

import pytest

from conftest import BIND_PASSWORD, CLIENT_SECRET

DEX = ("systemctl", "--user", "try-restart", "dex-app.service")
CRYPTPAD = ("systemctl", "--user", "try-restart", "cryptpad-app.service")
FILES = ["cryptpad/application_config.js", "cryptpad/config.js", "cryptpad/infra.js", "cryptpad/sso.js",
         "dex/config.yaml", "secrets/cryptpad.env", "secrets/dex.env", "secrets/oidc.env"]
SECRET_FILES = ["secrets/cryptpad.env", "secrets/dex.env"]
PUBLIC_FILES = ["cryptpad/application_config.js", "cryptpad/config.js", "cryptpad/infra.js", "cryptpad/sso.js",
                "dex/config.yaml"]


def mode(apply, name):
    return stat.S_IMODE(os.stat(apply.state / name).st_mode)


@pytest.fixture
def set_umask():
    old = os.umask(0o022)
    yield os.umask
    os.umask(old)


def search_filter(apply):
    return apply.dex()["connectors"][0]["config"]["userSearch"]["filter"]


@pytest.fixture
def team(make_directory):
    return make_directory("rfc2307", ["alice", "bob"], {"team": {"members": ["alice"]}})


# a second run


@pytest.mark.parametrize("schema, env", [
    ("rfc2307", {}),
    ("rfc2307", {"ACCESS_GROUP": "team"}),
    ("ad", {"ACCESS_GROUP": "team"}),
    ("rfc2307", {"DEX_OTP": "yes", "ADMIN_KEYS": "key+one/aaa= key-two_bbb=", "CRYPTPAD_GUEST_ACCESS": "no"}),
])
def test_second_run_changes_nothing(apply, make_directory, schema, env):
    apply.schema = schema
    apply.directory = make_directory(schema, ["alice"], {"team": {"members": ["alice"]}})
    apply(env)
    # One by one, not an exact list: the module may keep other files in these folders
    for name in FILES:
        assert name in apply.files()
    before = apply.snapshot()
    apply(env)
    assert apply.snapshot() == before
    assert apply.restarts == []


def test_second_run_on_a_removed_domain_changes_nothing(apply, team):
    apply.directory = team
    apply({"ACCESS_GROUP": "team", "DEX_OTP": "yes"})
    apply.removed = True
    apply({"ACCESS_GROUP": "team", "DEX_OTP": "yes"})
    before = apply.snapshot()
    apply({"ACCESS_GROUP": "team", "DEX_OTP": "yes"})
    assert apply.snapshot() == before
    assert apply.restarts == []


# the restarts


def test_first_run_restarts_dex_then_cryptpad(apply):
    apply()
    assert apply.restarts == [DEX, CRYPTPAD]


@pytest.mark.parametrize("change", [
    {"DEX_OTP": "yes"},
    {"ACCESS_GROUP": "team"},
])
def test_a_dex_change_restarts_dex_only(apply, team, change):
    apply.directory = team
    apply()
    apply(change)
    assert apply.restarts == [DEX]


def test_a_new_bind_password_restarts_dex_only(apply):
    apply()
    apply.bind_password = "new-password"
    apply()
    assert apply.restarts == [DEX]


def test_a_new_group_member_restarts_dex_only(apply, make_directory):
    apply.directory = make_directory("rfc2307", ["alice", "bob"], {"team": {"members": ["alice"]}})
    apply({"ACCESS_GROUP": "team"})
    apply.directory = make_directory("rfc2307", ["alice", "bob"], {"team": {"members": ["alice", "bob"]}})
    apply({"ACCESS_GROUP": "team"})
    assert apply.restarts == [DEX]
    assert search_filter(apply) == "(&(objectClass=posixAccount)(|(uid=alice)(uid=bob)))"


@pytest.mark.parametrize("change", [
    {"CRYPTPAD_GUEST_CREATION": "no"},
    {"CRYPTPAD_GUEST_ACCESS": "no"},
    {"CRYPTPAD_LOCAL_ACCOUNTS": "yes"},
    {"CRYPTPAD_PASSWORD": "yes"},
    {"TRAEFIK_LETS_ENCRYPT": "True"},
    {"ADMIN_KEYS": "key+one/aaa="},
])
def test_a_cryptpad_change_restarts_cryptpad_only(apply, change):
    apply()
    apply(change)
    assert apply.restarts == [CRYPTPAD]


def test_a_new_host_restarts_both(apply):
    apply()
    apply({"TRAEFIK_HOST": "other.example.org"})
    assert apply.restarts == [DEX, CRYPTPAD]


def test_a_new_client_secret_restarts_both(apply):
    apply()
    (apply.state / "secrets/oidc.env").write_text("OIDC_CLIENT_SECRET=another-secret\n")
    apply()
    assert apply.restarts == [DEX, CRYPTPAD]


def test_a_removed_domain_restarts_dex_only(apply, team):
    apply.directory = team
    apply({"ACCESS_GROUP": "team"})
    apply.removed = True
    apply({"ACCESS_GROUP": "team"})
    assert apply.restarts == [DEX]


@pytest.mark.parametrize("unit, expected", [
    ("dex-app.service", [DEX]),
    ("cryptpad-app.service", [DEX, CRYPTPAD]),
])
def test_a_failed_restart_fails_the_run(apply, unit, expected):
    apply.fail_restart = unit
    with pytest.raises(subprocess.CalledProcessError):
        apply()
    assert apply.restarts == expected


# the files with a secret


@pytest.mark.parametrize("mask", [0o000, 0o022, 0o077, 0o277])
def test_secret_files_are_private(apply, set_umask, mask):
    set_umask(mask)
    apply({"DEX_OTP": "yes"})
    assert [mode(apply, name) for name in SECRET_FILES] == [0o600, 0o600]


@pytest.mark.parametrize("mask", [0o000, 0o022, 0o077])
def test_public_files_are_readable_by_the_containers(apply, set_umask, mask):
    set_umask(mask)
    apply()
    assert [mode(apply, name) for name in PUBLIC_FILES] == [0o644] * len(PUBLIC_FILES)


def test_secret_files_stay_private_when_the_secret_changes(apply):
    apply()
    apply.bind_password = "new-password"
    (apply.state / "secrets/oidc.env").write_text("OIDC_CLIENT_SECRET=another-secret\n")
    apply()
    assert [mode(apply, name) for name in SECRET_FILES] == [0o600, 0o600]
    assert apply.text("secrets/dex.env") == "DEX_CLIENT_SECRET=another-secret\nDEX_LDAP_BINDPW=new-password\n"
    assert apply.text("secrets/cryptpad.env") == "CPAD_SSO_CLIENT_SECRET=another-secret\n"


def test_secret_files_stay_private_on_a_removed_domain(apply):
    apply.removed = True
    apply()
    assert [mode(apply, name) for name in SECRET_FILES] == [0o600, 0o600]


def test_secret_files_content(apply):
    apply()
    assert apply.text("secrets/dex.env") == f"DEX_CLIENT_SECRET={CLIENT_SECRET}\nDEX_LDAP_BINDPW={BIND_PASSWORD}\n"
    assert apply.text("secrets/cryptpad.env") == f"CPAD_SSO_CLIENT_SECRET={CLIENT_SECRET}\n"


@pytest.mark.parametrize("removed", [False, True])
def test_no_secret_in_the_other_files(apply, removed):
    apply({"DEX_OTP": "yes"})
    apply.removed = removed
    apply({"DEX_OTP": "yes"})
    for name in apply.files():
        if name.startswith("secrets/"):
            continue
        assert CLIENT_SECRET not in apply.text(name), name
        assert BIND_PASSWORD not in apply.text(name), name


def test_no_temporary_file_is_left(apply):
    apply({"DEX_OTP": "yes"})
    apply({"DEX_OTP": "no", "CRYPTPAD_PASSWORD": "yes"})
    # A half written file would stay behind as name.tmp, and a rerun would trip on it
    assert [name for name in apply.files() if name.endswith(".tmp")] == []
