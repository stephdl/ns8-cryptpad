#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import urllib.request

import ldap3
import pytest
from ldap3.utils.conv import escape_filter_chars
from ldap3.utils.dn import escape_rdn

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/unit/stubs"))

# Imported here so the stub is the agent of every test, never found by luck
import agent  # noqa: E402,F401
import agent.ldapproxy  # noqa: E402,F401

SCRIPT = ROOT / "imageroot/bin/cryptpad-apply-config"
BASE = "dc=example,dc=org"
BIND_DN = "cn=svc," + BASE
BIND_PASSWORD = "svc-password"
# Taken before the guard below replaces it: the fake directory needs the real class
REAL_CONNECTION = ldap3.Connection


@pytest.fixture(autouse=True)
def guards(monkeypatch):
    """A test never runs a real command, opens a real connection or reaches a network."""
    def not_faked(*args, **kwargs):
        pytest.fail(f"command not faked by this test: {args}")

    def no_network(*args, **kwargs):
        pytest.fail(f"network access not allowed in a test: {args}")

    for name in ("run", "Popen"):
        monkeypatch.setattr(subprocess, name, not_faked)
    monkeypatch.setattr(os, "system", not_faked)
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    monkeypatch.setattr(ldap3, "Connection", no_network)
    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)


@pytest.fixture
def ca(tmp_path, monkeypatch):
    """The script, loaded without running it, in an empty state directory."""
    # Every path of the script is relative to its state directory
    monkeypatch.chdir(tmp_path)
    loader = importlib.machinery.SourceFileLoader("cryptpad_apply_config", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Directory:
    """A small fake directory on the mock connection of ldap3, so the real filters of the script run."""

    def __init__(self, schema, users, groups):
        """Users are login names. Groups map a name to {"members": [...], "groups": [...]}:
        on AD, the members of a listed group count as members too."""
        self.schema = schema
        self.groups = groups
        self.server = ldap3.Server("ldap.test", get_info=ldap3.NONE)
        self.conn = REAL_CONNECTION(self.server, user=BIND_DN, password=BIND_PASSWORD,
                                    client_strategy=ldap3.MOCK_SYNC, raise_exceptions=True)
        self.conn.strategy.add_entry(BIND_DN, {"userPassword": BIND_PASSWORD, "objectClass": ["top"]})
        self.conn.bind()
        for uid in users:
            self.add_user(uid)
        for name, group in groups.items():
            self.add_group(name, group)
        # Every (base, filter, attributes) the script searched with
        self.searches = []
        # Set to a number of searches: the directory fails from this one on
        self.fail_at = None
        self.unbinds = 0
        self.real_search = self.conn.search
        self.conn.search = self.search
        # The script closes the connection: the test still needs it to try the filter it got
        self.real_unbind = self.conn.unbind
        self.conn.unbind = self.unbind

    def group_dn(self, name):
        # A real DN escapes its own special characters
        name = escape_rdn(name)
        if self.schema == "ad":
            return f"CN={name},OU=Groups,{BASE}"
        return f"cn={name},ou=groups,{BASE}"

    def add_user(self, uid):
        if self.schema == "ad":
            direct = [self.group_dn(n) for n, g in self.groups.items() if uid in g.get("members", [])]
            self.conn.strategy.add_entry(f"CN={uid},OU=People,{BASE}", {
                "objectClass": ["top", "person", "organizationalPerson", "user"],
                "objectCategory": "person", "sAMAccountName": uid, "memberOf": direct})
        else:
            self.conn.strategy.add_entry(f"uid={uid},ou=people,{BASE}", {
                "objectClass": ["top", "posixAccount", "inetOrgPerson"], "uid": uid, "cn": uid})

    def add_group(self, name, group):
        if self.schema == "ad":
            self.conn.strategy.add_entry(self.group_dn(name), {"objectClass": ["top", "group"], "cn": name})
            return
        attributes = {"objectClass": ["top", "posixGroup"], "cn": name}
        if group.get("members"):
            attributes["memberUid"] = list(group["members"])
        self.conn.strategy.add_entry(self.group_dn(name), attributes)

    def unbind(self):
        self.unbinds += 1

    def search(self, base, search_filter, **kwargs):
        self.searches.append((base, search_filter, kwargs.get("attributes")))
        if self.fail_at is not None and len(self.searches) >= self.fail_at:
            raise ldap3.core.exceptions.LDAPSocketReceiveError("directory is down")
        return self.real_search(base, self.expand_chain_rule(search_filter), **kwargs)

    def expand_chain_rule(self, search_filter):
        """The mock does not know the nested group rule of AD: do here what AD does."""
        marker = "(memberOf:1.2.840.113556.1.4.1941:="
        if marker not in search_filter:
            return search_filter
        start = search_filter.index(marker)
        end = search_filter.index(")", start + len(marker))
        escaped = search_filter[start + len(marker):end]
        found = [n for n in self.groups if escape_filter_chars(self.group_dn(n)) == escaped]
        if not found:
            # The filter holds another DN than the group asked for: the mock answers nothing
            return "(cn=no-such-entry-in-the-test-directory)"
        inside = {found[0]}
        todo = [found[0]]
        while todo:
            for child in self.groups[todo.pop()].get("groups", []):
                if child not in inside:
                    inside.add(child)
                    todo.append(child)
        clause = "(|" + "".join("(memberOf=" + escape_filter_chars(self.group_dn(n)) + ")"
                                for n in sorted(inside)) + ")"
        return search_filter[:start] + clause + search_filter[end + 1:]

    @staticmethod
    def expand_not_or(search_filter):
        """The mock gets (!(|(a)(b))) wrong and lets a and b match: write it as (&(!(a))(!(b)))."""
        def rewrite(found):
            return "(&" + "".join(f"(!{term})" for term in re.findall(r"\([^()]*\)", found.group(1))) + ")"

        return re.sub(r"\(!\(\|((?:\([^()]*\))+)\)\)", rewrite, search_filter)

    def who_matches(self, clause):
        """The users that the filter of Dex would let in: the way Dex builds it from the clause."""
        if self.schema == "ad":
            user_class, attr = "(&(objectClass=user)(objectCategory=person))", "sAMAccountName"
        else:
            user_class, attr = "(objectClass=posixAccount)", "uid"
        # An independent search on the same mock, outside the list of searches of the script
        self.real_search(BASE, self.expand_chain_rule(self.expand_not_or(f"(&{user_class}{clause})")),
                         attributes=[attr])
        return sorted(str(entry[attr]) for entry in self.conn.entries)


@pytest.fixture
def make_directory():
    """Build a fake directory of the given schema, with its users and groups."""
    return Directory


# The settings of the module that the script reads. Each run starts from these, with nothing else set.
OPTIONS = ["ACCESS_GROUP", "ADMIN_KEYS", "CRYPTPAD_GUEST_ACCESS", "CRYPTPAD_GUEST_CREATION",
           "CRYPTPAD_LOCAL_ACCOUNTS", "CRYPTPAD_PASSWORD", "DEX_OTP", "TRAEFIK_LETS_ENCRYPT"]
BASE_ENV = {"USER_DOMAIN": "example.org", "TRAEFIK_HOST": "cryptpad.example.org",
            "SANDBOX_HOST": "sandbox.example.org"}
CLIENT_SECRET = "oidc-secret"


class Apply:
    """Runs main() in an empty state directory, with a fake user domain and a recorded systemctl."""

    def __init__(self, ca, monkeypatch, state):
        self.ca = ca
        self.monkeypatch = monkeypatch
        self.state = state
        self.schema = "rfc2307"
        # Set to True: the user domain is gone
        self.removed = False
        self.bind_password = BIND_PASSWORD
        # Set to a list of login names: the core hides these, instead of its own list for the schema
        self.hidden = None
        # A Directory, for a run with an access group
        self.directory = None
        # The systemctl commands of the last run
        self.restarts = []
        # A unit name: its restart fails
        self.fail_restart = None
        # Name of an Ldapproxy method that raises
        self.fail_lookup = None
        (state / "secrets").mkdir()
        (state / "secrets/oidc.env").write_text(f"OIDC_CLIENT_SECRET={CLIENT_SECRET}\n")
        monkeypatch.setattr(ca, "Ldapproxy", self.ldapproxy)
        monkeypatch.setattr(agent, "run_helper", self.run_helper, raising=False)

    def hidden_users(self):
        if self.hidden is not None:
            return self.hidden
        return {"ad": ["Guest", "krbtgt", "ldapservice"]}.get(self.schema, [])

    def ldapproxy(self):
        apply = self

        class Fake:
            def get_domain(self, name):
                if apply.fail_lookup == "get_domain":
                    raise RuntimeError("redis is down")
                if name != BASE_ENV["USER_DOMAIN"]:
                    pytest.fail(f"unexpected domain {name}")
                if apply.removed:
                    return None
                return {"host": "127.0.0.1", "schema": apply.schema, "base_dn": BASE, "port": "20001",
                        "bind_dn": BIND_DN, "bind_password": apply.bind_password}

            # Same result as the core: users that never sign in are left out of the filter
            def get_ldap_users_search_filter_clause(self, name):
                if apply.fail_lookup == "get_ldap_users_search_filter_clause":
                    raise RuntimeError("redis is down")
                if not apply.hidden_users():
                    return ""
                attr = "sAMAccountName" if apply.schema == "ad" else "uid"
                return "(!(|" + "".join(f"({attr}={u})" for u in apply.hidden_users()) + "))"

        return Fake()

    def run_helper(self, *args, **kwargs):
        self.restarts.append(args)
        code = 1 if args[-1] == self.fail_restart else 0
        return subprocess.CompletedProcess(args, code)

    def __call__(self, env=None):
        """Run the script with these settings."""
        self.restarts = []
        for name in OPTIONS:
            self.monkeypatch.delenv(name, raising=False)
        for name, value in {**BASE_ENV, **(env or {})}.items():
            self.monkeypatch.setenv(name, value)

        def connect(*args, **kwargs):
            if self.directory is None:
                pytest.fail("no connection to the directory expected in this run")
            return self.directory.conn

        self.monkeypatch.setattr(self.ca, "Connection", connect)
        self.ca.main()

    def text(self, path):
        return (self.state / path).read_text()

    def dex(self):
        return json.loads(self.text("dex/config.yaml"))

    def files(self):
        return sorted(str(p.relative_to(self.state)) for p in self.state.rglob("*") if p.is_file())

    def snapshot(self):
        """Everything that tells a file was written again: its new inode and time, and its content."""
        return {name: (os.stat(self.state / name).st_ino, os.stat(self.state / name).st_mtime_ns,
                       self.text(name)) for name in self.files()}


@pytest.fixture
def apply(ca, monkeypatch, tmp_path):
    return Apply(ca, monkeypatch, tmp_path)
