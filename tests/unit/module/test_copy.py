#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A copy keeps the settings of its source, and a domain that comes back is bound again."""

import io
import json
import os
import runpy
import sys
import types

import agent
import pytest
from conftest import ROOT

CONFIGURE = "actions/configure-module/"
DOMAIN = "ldap.example.org"
HOST = "cryptpad.example.org"
SANDBOX = "sandbox.example.org"
SAVED = {"TRAEFIK_HOST": HOST, "SANDBOX_HOST": SANDBOX, "USER_DOMAIN": DOMAIN}
REQUEST = {"host": HOST, "sandbox_host": SANDBOX, "user_domain": DOMAIN}
APPLY = ("runagent", "cryptpad-apply-config")
SOURCE = {
    **SAVED,
    "TRAEFIK_LETS_ENCRYPT": "True",
    "ACCESS_GROUP": "team",
    "CRYPTPAD_OFFICE": "yes",
    "CRYPTPAD_GUEST_CREATION": "no",
    "CRYPTPAD_GUEST_ACCESS": "yes",
    "DEX_OTP": "yes",
    "CRYPTPAD_PASSWORD": "yes",
    "CRYPTPAD_LOCAL_ACCOUNTS": "no",
    "ADMIN_KEYS": "key1 key2",
}


@pytest.fixture
def script(tmp_path, monkeypatch, capsys):
    """Run one script of imageroot with a fake cluster, and give back what it did."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(ROOT / "imageroot/pypkg"))
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets/oidc.env").touch()

    def run(name, data, env, domains=(), bound=(), hosts_in_use=(), routes=None):
        done = types.SimpleNamespace(code=0, binds=[], helpers=[], tasks=[], env={}, output=None)

        def helper(*args):
            done.helpers.append(args)
            return types.SimpleNamespace(check_returncode=lambda: None)

        def task(agent_id, action, data):
            done.tasks.append((action, data))
            return {"exit_code": 0}

        ldapproxy = types.ModuleType("agent.ldapproxy")
        ldapproxy.Ldapproxy = lambda: types.SimpleNamespace(
            get_domains_list=lambda: list(domains), get_domain=lambda name: {"port": 20000})
        monkeypatch.setitem(sys.modules, "agent.ldapproxy", ldapproxy)
        for key, value in {
            "set_weight": lambda *args: None,
            "set_status": lambda status: None,
            "set_env": done.env.__setitem__,
            "assert_exp": lambda ok, message="": None if ok else pytest.fail(message),
            "tasks": types.SimpleNamespace(run=task),
            "redis_connect": lambda **kwargs: None,
            "get_bound_domain_list": lambda rdb: list(bound),
            "bind_user_domains": lambda names, check=False: done.binds.append(names),
            "http_route_in_use": lambda domain: domain in hosts_in_use,
            "get_route": lambda instance: (routes or {}).get(instance, {}),
            "run_helper": helper,
        }.items():
            monkeypatch.setattr(agent, key, value, raising=False)
        monkeypatch.setattr(os, "environ", {"MODULE_ID": "cryptpad1", "AGENT_ID": "module/cryptpad1", **env})
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(data)))
        try:
            runpy.run_path(str(ROOT / "imageroot" / name), run_name="__main__")
        except SystemExit as stop:
            done.code = stop.code or 0
        out = capsys.readouterr().out
        done.output = json.loads(out) if out else None
        return done

    return run


@pytest.mark.parametrize("action, data, env", [
    ("clone-module", {"replace": False}, SOURCE),
    ("clone-module", {"replace": True}, SOURCE),
    ("restore-module", {"replace": False, "environment": SOURCE}, {}),
    ("restore-module", {"replace": True, "environment": SOURCE}, {}),
])
def test_a_copy_keeps_every_setting_but_the_certificate(script, action, data, env):
    # The domain is not in the cluster: the copy is configured even so
    done = script(f"actions/{action}/50configure", data, env)
    assert done.tasks == [("configure-module", {
        **REQUEST, "lets_encrypt": False, "access_group": "team", "office": True,
        "guest_creation": False, "guest_access": True, "otp": True, "cryptpad_password": True,
        "local_accounts": False, "admin_keys": ["key1", "key2"]})]


def test_the_copy_sends_every_field_of_the_schema(script):
    done = script("actions/clone-module/50configure", {}, SOURCE)
    schema = json.loads((ROOT / "imageroot" / CONFIGURE / "validate-input.json").read_text())
    assert set(done.tasks[0][1]) == set(schema["properties"])


@pytest.mark.parametrize("action, data", [
    ("clone-module", {}), ("restore-module", {"environment": {"TRAEFIK_HOST": ""}})])
def test_a_never_configured_source_is_not_configured(script, action, data):
    assert script(f"actions/{action}/50configure", data, {}).tasks == []


def test_the_saved_hosts_are_accepted_even_when_used_elsewhere(script):
    done = script(CONFIGURE + "01validation", REQUEST, SAVED, hosts_in_use=[HOST, SANDBOX])
    assert done.code == 0


@pytest.mark.parametrize("field, host", [("host", HOST), ("sandbox_host", SANDBOX)])
def test_a_new_host_used_elsewhere_is_refused(script, field, host):
    env = {**SAVED, "TRAEFIK_HOST": "old.example.org", "SANDBOX_HOST": "old-sandbox.example.org"}
    done = script(CONFIGURE + "01validation", REQUEST, env, [DOMAIN], hosts_in_use=[host])
    assert done.code == 3
    assert (done.output[0]["field"], done.output[0]["error"]) == (field, "domain_already_used_in_traefik")


def test_the_host_of_our_own_route_is_accepted(script):
    done = script(CONFIGURE + "01validation", REQUEST, {}, [DOMAIN], hosts_in_use=[HOST],
                  routes={"cryptpad1": {"host": HOST}})
    assert done.code == 0


@pytest.mark.parametrize("saved, domains, code", [
    ("", [DOMAIN], 0), (DOMAIN, [], 0), ("", [], 3), ("other.example.org", [], 3)])
def test_only_a_new_unknown_domain_is_refused(script, saved, domains, code):
    done = script(CONFIGURE + "01validation", REQUEST, {**SAVED, "USER_DOMAIN": saved}, domains)
    assert done.code == code


@pytest.mark.parametrize("domains, binds", [([DOMAIN], [[DOMAIN]]), ([], [])])
def test_a_missing_domain_is_not_bound(script, domains, binds):
    done = script(CONFIGURE + "30bind_user_domains", None, SAVED, domains)
    assert (done.code, done.binds) == (0, binds)


@pytest.mark.parametrize("data", [{"domain": DOMAIN}, {"domains": [DOMAIN]}])
@pytest.mark.parametrize("domains, bound, binds", [
    # It comes back, it changes, it goes away
    ([DOMAIN], [], [[DOMAIN]]), ([DOMAIN], [DOMAIN], []), ([], [DOMAIN], [])])
def test_a_domain_event_applies_the_settings(script, data, domains, bound, binds):
    done = script("bin/cryptpad-domain-changed", data, SAVED, domains, bound)
    assert (done.code, done.binds, done.helpers) == (0, binds, [APPLY])


@pytest.mark.parametrize("data, env", [
    ({"domain": "other.example.org"}, SAVED), ({"domain": ""}, {**SAVED, "USER_DOMAIN": ""}),
    ({"domain": DOMAIN}, {"USER_DOMAIN": DOMAIN})])
def test_other_events_are_ignored(script, data, env):
    done = script("bin/cryptpad-domain-changed", data, env, [DOMAIN])
    assert (done.code, done.binds, done.helpers) == (0, [], [])
