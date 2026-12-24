#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A call that a test did not fake must fail it, even where the module catches every Exception."""

import os
import socket
import subprocess
import urllib.request

import pytest

from conftest import BASE, BIND_DN, BIND_PASSWORD


def swallow(call):
    try:
        call()
    except Exception:
        pass


def test_agent_call_not_faked(ca):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.agent.run_helper("systemctl", "--user", "try-restart", "dex-app.service"))


def test_ldapproxy_not_faked(ca):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.Ldapproxy())


def test_unknown_agent_name_not_faked(ca):
    # The stub does not define these, and a plain AttributeError would be swallowed
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.agent.unset_env("X"))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.agent.assert_exp(False))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.agent.tasks.run("module/x", "action"))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: ca.agent.tasks.other())


def test_dunder_names_stay_attribute_errors(ca):
    assert not hasattr(ca.agent, "__wrapped__")
    assert not hasattr(ca.agent.tasks, "__wrapped__")


def test_command_not_faked(ca):
    with pytest.raises(pytest.fail.Exception, match="command not faked"):
        swallow(lambda: subprocess.run(["true"]))
    with pytest.raises(pytest.fail.Exception, match="command not faked"):
        swallow(lambda: subprocess.Popen(["true"]))
    with pytest.raises(pytest.fail.Exception, match="command not faked"):
        swallow(lambda: os.system("true"))


def test_network_not_faked(ca):
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        swallow(lambda: urllib.request.urlopen("http://127.0.0.1/"))
    sock = socket.socket()
    try:
        for call in (lambda: sock.connect(("127.0.0.1", 1)), lambda: sock.connect_ex(("127.0.0.1", 1)),
                     lambda: sock.sendto(b"x", ("127.0.0.1", 1)), lambda: socket.getaddrinfo("localhost", 1)):
            with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
                swallow(call)
    finally:
        sock.close()


def test_connection_not_faked_in_group_filter(ca):
    # group_filter catches every Exception around the bind: only a failure that is not an Exception gets out
    domain = {"schema": "rfc2307", "base_dn": BASE, "host": "10.0.0.1", "port": "389",
              "bind_dn": BIND_DN, "bind_password": BIND_PASSWORD}
    with pytest.raises(pytest.fail.Exception, match="network access not allowed"):
        ca.group_filter(domain, "team")
