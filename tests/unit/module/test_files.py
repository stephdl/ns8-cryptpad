#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""The content of the files that the script writes: Dex, and the CryptPad JavaScript."""


import pytest

from conftest import BASE, BIND_DN, CLIENT_SECRET

# Written by hand: matches no user, whatever the schema
DENY_ALL = "(&(uid=*)(!(uid=*)))"
USER_CLASS = {"rfc2307": "(objectClass=posixAccount)", "ad": "(&(objectClass=user)(objectCategory=person))"}
HIDDEN_AD = "(!(|(sAMAccountName=Guest)(sAMAccountName=krbtgt)(sAMAccountName=ldapservice)))"
TEAM_AD = "(memberOf:1.2.840.113556.1.4.1941:=CN=team,OU=Groups,dc=example,dc=org)"
MFA = {
    "authenticators": [{"id": "totp", "type": "TOTP", "config": {"issuer": "CryptPad cryptpad.example.org"}}],
    "defaultMFAChain": ["totp"],
}
SCHEMAS = ["rfc2307", "ad"]


@pytest.fixture(params=SCHEMAS)
def schema(request):
    return request.param


def search(apply):
    return apply.dex()["connectors"][0]["config"]["userSearch"]


def sign_in(directory, apply):
    """The users that the filter of Dex lets in. Without the user class, which the directory adds."""
    prefix = "(&" + USER_CLASS[apply.schema]
    filter_ = search(apply)["filter"]
    assert filter_.startswith(prefix) and filter_.endswith(")")
    return directory.who_matches(filter_[len(prefix):-1])


# dex_config: the filter


def test_openldap_filter_without_group(apply):
    apply()
    assert search(apply)["filter"] == "(&(objectClass=posixAccount))"


def test_ad_filter_without_group_hides_accounts(apply):
    apply.schema = "ad"
    apply()
    assert search(apply)["filter"] == "(&(&(objectClass=user)(objectCategory=person))" + HIDDEN_AD + ")"


def test_openldap_filter_with_group(apply, make_directory):
    apply.directory = make_directory("rfc2307", ["alice", "bob", "carol"], {"team": {"members": ["bob", "alice"]}})
    apply({"ACCESS_GROUP": "team"})
    assert search(apply)["filter"] == "(&(objectClass=posixAccount)(|(uid=alice)(uid=bob)))"


def test_ad_filter_with_group(apply, make_directory):
    apply.schema = "ad"
    apply.directory = make_directory("ad", ["alice"], {"team": {"members": ["alice"]}})
    apply({"ACCESS_GROUP": "team"})
    assert search(apply)["filter"] == "(&(&(objectClass=user)(objectCategory=person))" + HIDDEN_AD + TEAM_AD + ")"


def test_login_field(apply, schema):
    apply.schema = schema
    apply()
    login = {"rfc2307": "uid", "ad": "sAMAccountName"}[schema]
    found = search(apply)
    assert (found["username"], found["idAttr"], found["preferredUsernameAttr"]) == (login, login, login)


def test_everyone_signs_in_without_group(apply, make_directory, schema):
    apply.schema = schema
    apply.directory = make_directory(schema, ["alice", "bob"], {})
    apply()
    assert sign_in(apply.directory, apply) == ["alice", "bob"]


def test_openldap_hidden_accounts_are_in_the_filter(apply, make_directory):
    # The core hides none on OpenLDAP today: the script must still use what it is given
    apply.hidden = ["bob"]
    apply.directory = make_directory("rfc2307", ["alice", "bob"], {})
    apply()
    assert search(apply)["filter"] == "(&(objectClass=posixAccount)(!(|(uid=bob))))"
    assert sign_in(apply.directory, apply) == ["alice"]


def test_ad_hidden_accounts_cannot_sign_in(apply, make_directory):
    apply.schema = "ad"
    apply.directory = make_directory("ad", ["alice", "Guest", "krbtgt", "ldapservice"], {})
    apply()
    assert sign_in(apply.directory, apply) == ["alice"]


def test_only_the_group_signs_in(apply, make_directory, schema):
    apply.schema = schema
    apply.directory = make_directory(schema, ["alice", "bob", "carol"], {"team": {"members": ["alice", "bob"]}})
    apply({"ACCESS_GROUP": "team"})
    assert sign_in(apply.directory, apply) == ["alice", "bob"]


def test_ad_hidden_account_in_the_group_cannot_sign_in(apply, make_directory):
    apply.schema = "ad"
    apply.directory = make_directory("ad", ["alice", "Guest"], {"team": {"members": ["alice", "Guest"]}})
    apply({"ACCESS_GROUP": "team"})
    assert sign_in(apply.directory, apply) == ["alice"]


def test_ad_nested_group_signs_in(apply, make_directory):
    apply.schema = "ad"
    groups = {"team": {"members": ["alice"], "groups": ["inner"]}, "inner": {"members": ["bob"]}}
    apply.directory = make_directory("ad", ["alice", "bob", "carol"], groups)
    apply({"ACCESS_GROUP": "team"})
    assert sign_in(apply.directory, apply) == ["alice", "bob"]


def test_missing_group_lets_nobody_in(apply, make_directory, schema):
    apply.schema = schema
    apply.directory = make_directory(schema, ["alice"], {"team": {"members": ["alice"]}})
    apply({"ACCESS_GROUP": "gone"})
    assert DENY_ALL in search(apply)["filter"]
    assert sign_in(apply.directory, apply) == []


# dex_config: the other values


def test_dex_values(apply):
    apply()
    config = apply.dex()
    assert config["issuer"] == "https://cryptpad.example.org/dex"
    assert config["staticClients"] == [{"id": "cryptpad", "name": "CryptPad", "secretEnv": "DEX_CLIENT_SECRET",
                                        "redirectURIs": ["https://cryptpad.example.org/ssoauth"]}]
    assert config["enablePasswordDB"] is False
    connector, = config["connectors"]
    assert (connector["type"], connector["id"], connector["name"]) == ("ldap", "ldap", "example.org")
    assert connector["config"]["host"] == "cluster-localnode:20001"
    assert connector["config"]["bindDN"] == BIND_DN
    # The password comes from the environment of Dex, never from this file
    assert connector["config"]["bindPW"] == "$DEX_LDAP_BINDPW"
    found = connector["config"]["userSearch"]
    assert found["baseDN"] == BASE
    assert found["emailSuffix"] == "example.org"
    assert found["nameAttr"] == "displayName"


# set_otp


def otp_state(apply):
    config = apply.dex()
    return "sessions" in config, "mfa" in config, "DEX_SESSIONS_ENABLED=true\n" in apply.text("secrets/dex.env")


def test_otp_on_adds_both_sections_and_the_variable(apply):
    apply({"DEX_OTP": "yes"})
    config = apply.dex()
    assert config["sessions"] == {}
    assert config["mfa"] == MFA
    assert apply.text("secrets/dex.env") == (
        f"DEX_CLIENT_SECRET={CLIENT_SECRET}\nDEX_LDAP_BINDPW=svc-password\nDEX_SESSIONS_ENABLED=true\n")


@pytest.mark.parametrize("value", [None, "no", "", "true", "YES"])
def test_otp_off_adds_nothing(apply, value):
    apply({} if value is None else {"DEX_OTP": value})
    assert otp_state(apply) == (False, False, False)
    assert apply.text("secrets/dex.env") == f"DEX_CLIENT_SECRET={CLIENT_SECRET}\nDEX_LDAP_BINDPW=svc-password\n"


def test_otp_turned_off_removes_both_sections_and_the_variable(apply):
    apply({"DEX_OTP": "yes"})
    assert otp_state(apply) == (True, True, True)
    apply({"DEX_OTP": "no"})
    assert otp_state(apply) == (False, False, False)


def test_otp_turned_on_again(apply):
    apply({"DEX_OTP": "yes"})
    apply({"DEX_OTP": "no"})
    apply({"DEX_OTP": "yes"})
    assert apply.dex()["mfa"] == MFA
    assert otp_state(apply) == (True, True, True)


def test_set_otp_keeps_the_rest_of_the_config(ca):
    config = {"issuer": "x", "sessions": {}, "mfa": {"old": 1}}
    ca.set_otp(config, {"DEX_OTP": "no"})
    assert config == {"issuer": "x"}


def test_set_otp_twice_does_not_grow(ca):
    config = {"issuer": "x"}
    env = {"DEX_OTP": "yes", "TRAEFIK_HOST": "cryptpad.example.org"}
    ca.set_otp(config, env)
    ca.set_otp(config, env)
    assert config == {"issuer": "x", "sessions": {}, "mfa": MFA}


# a removed user domain

NOBODY = f"(&(objectClass=posixAccount){DENY_ALL})"


def configure(apply, make_directory, schema, env):
    """A first run with the domain, with an access group."""
    apply.schema = schema
    apply.directory = make_directory(schema, ["alice"], {"team": {"members": ["alice"]}})
    apply({"ACCESS_GROUP": "team", **env})
    apply.directory = None
    apply.removed = True


def test_removed_domain_matches_nobody_and_keeps_the_rest(apply, make_directory, schema):
    configure(apply, make_directory, schema, {})
    before = apply.dex()
    apply({"ACCESS_GROUP": "team"})
    after = apply.dex()
    assert search(apply)["filter"] == NOBODY
    # Dex puts the connector id in the subject claim: another one loses the documents
    assert after["connectors"][0]["id"] == before["connectors"][0]["id"]
    del before["connectors"], after["connectors"]
    assert after == before


def test_removed_domain_follows_a_new_host(apply, make_directory):
    configure(apply, make_directory, "rfc2307", {})
    apply({"TRAEFIK_HOST": "new.example.org"})
    assert apply.dex()["issuer"] == "https://new.example.org/dex"


def test_removed_domain_keeps_the_secrets(apply, make_directory):
    configure(apply, make_directory, "rfc2307", {})
    before = apply.text("secrets/dex.env")
    apply({"ACCESS_GROUP": "team"})
    assert before == f"DEX_CLIENT_SECRET={CLIENT_SECRET}\nDEX_LDAP_BINDPW=svc-password\n"
    assert apply.text("secrets/dex.env") == before


def test_removed_domain_says_so(apply, make_directory, capsys):
    configure(apply, make_directory, "rfc2307", {})
    capsys.readouterr()
    apply({"ACCESS_GROUP": "team"})
    assert "User domain example.org not found, sign-in is disabled" in capsys.readouterr().err


def test_removed_domain_with_otp_turned_on(apply, make_directory, schema):
    configure(apply, make_directory, schema, {})
    apply({"ACCESS_GROUP": "team", "DEX_OTP": "yes"})
    assert otp_state(apply) == (True, True, True)
    assert apply.dex()["mfa"] == MFA
    assert search(apply)["filter"] == NOBODY


def test_removed_domain_with_otp_turned_off(apply, make_directory, schema):
    configure(apply, make_directory, schema, {"DEX_OTP": "yes"})
    assert otp_state(apply) == (True, True, True)
    apply({"ACCESS_GROUP": "team", "DEX_OTP": "no"})
    assert otp_state(apply) == (False, False, False)
    assert search(apply)["filter"] == NOBODY


def test_removed_domain_without_a_dex_file_lets_nobody_in(apply):
    # A restore: Dex does not start without its file
    apply.removed = True
    apply()
    assert search(apply)["filter"] == NOBODY


def test_removed_domain_without_a_dex_file_still_writes_the_secrets(apply):
    apply.removed = True
    apply({"DEX_OTP": "yes"})
    assert apply.text("secrets/dex.env") == f"DEX_CLIENT_SECRET={CLIENT_SECRET}\nDEX_LDAP_BINDPW=\nDEX_SESSIONS_ENABLED=true\n"


def test_removed_domain_still_writes_the_cryptpad_files(apply):
    apply.removed = True
    apply()
    assert {"cryptpad/config.js", "cryptpad/sso.js", "cryptpad/application_config.js"} <= set(apply.files())


# the lookups that fail


def test_a_failing_domain_lookup_writes_no_config(apply):
    apply.fail_lookup = "get_domain"
    with pytest.raises(RuntimeError):
        apply()
    assert not {"dex/config.yaml", "secrets/dex.env", "cryptpad/config.js"} & set(apply.files())


def test_a_failing_hidden_users_lookup_writes_no_dex_config(apply):
    apply.fail_lookup = "get_ldap_users_search_filter_clause"
    with pytest.raises(RuntimeError):
        apply()
    assert not {"dex/config.yaml", "secrets/dex.env"} & set(apply.files())


# config.js


def test_config_origins(apply):
    apply()
    config = apply.text("cryptpad/config.js")
    assert '    httpUnsafeOrigin: "https://cryptpad.example.org",\n' in config
    assert '    httpSafeOrigin: "https://sandbox.example.org",\n' in config


def test_config_admin_keys_empty(apply):
    apply()
    assert "    adminKeys: [],\n" in apply.text("cryptpad/config.js")


def test_config_admin_keys_one(apply):
    apply({"ADMIN_KEYS": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="})
    assert '    adminKeys: ["AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="],\n' in apply.text("cryptpad/config.js")


def test_config_admin_keys_two(apply):
    apply({"ADMIN_KEYS": "key+one/aaa= key-two_bbb="})
    assert '    adminKeys: ["key+one/aaa=", "key-two_bbb="],\n' in apply.text("cryptpad/config.js")


def test_config_admin_key_cannot_close_its_string(apply):
    apply({"ADMIN_KEYS": 'x"];process.exit();//'})
    assert '    adminKeys: ["x\\"];process.exit();//"],\n' in apply.text("cryptpad/config.js")


def test_config_has_no_settings_of_the_options(apply):
    apply({"CRYPTPAD_GUEST_CREATION": "no", "CRYPTPAD_GUEST_ACCESS": "no"})
    assert "disableAnonymous" not in apply.text("cryptpad/config.js")


# application_config.js: the guest options


@pytest.mark.parametrize("env, creation, access", [
    ({}, "false", "false"),
    ({"CRYPTPAD_GUEST_CREATION": "yes", "CRYPTPAD_GUEST_ACCESS": "yes"}, "false", "false"),
    ({"CRYPTPAD_GUEST_CREATION": "no"}, "true", "false"),
    ({"CRYPTPAD_GUEST_ACCESS": "no"}, "false", "true"),
    ({"CRYPTPAD_GUEST_CREATION": "no", "CRYPTPAD_GUEST_ACCESS": "no"}, "true", "true"),
])
def test_guest_options(apply, env, creation, access):
    apply(env)
    text = apply.text("cryptpad/application_config.js")
    assert f"    AppConfig.disableAnonymousPadCreation = {creation};\n" in text
    assert f"    AppConfig.disableAnonymousStore = {creation};\n" in text
    assert f"    if ({access}) {{\n" in text


def test_guest_access_off_asks_every_app_to_sign_in(apply):
    apply({"CRYPTPAD_GUEST_ACCESS": "no"})
    text = apply.text("cryptpad/application_config.js")
    assert "AppConfig.registeredOnlyTypes = AppConfig.availablePadTypes.slice();" in text


def test_application_config_hides_the_force_2fa_switch(apply):
    apply()
    assert 'data-item="forcemfa"] { display: none !important; }' in apply.text("cryptpad/application_config.js")


# sso.js: the security options


@pytest.mark.parametrize("env, verify", [
    ({}, "false"),
    ({"TRAEFIK_LETS_ENCRYPT": "False"}, "false"),
    ({"TRAEFIK_LETS_ENCRYPT": "True"}, "true"),
])
def test_certificate_check(apply, env, verify):
    apply(env)
    assert f"    agent: new Https.Agent({{ rejectUnauthorized: {verify} }}),\n" in apply.text("cryptpad/sso.js")


@pytest.mark.parametrize("env, enforced", [
    ({}, "true"),
    ({"CRYPTPAD_LOCAL_ACCOUNTS": "no"}, "true"),
    ({"CRYPTPAD_LOCAL_ACCOUNTS": "yes"}, "false"),
])
def test_local_accounts(apply, env, enforced):
    apply(env)
    assert f"    enforced: {enforced},\n" in apply.text("cryptpad/sso.js")


@pytest.mark.parametrize("env, allowed", [
    ({}, "false"),
    ({"CRYPTPAD_PASSWORD": "no"}, "false"),
    ({"CRYPTPAD_PASSWORD": "yes"}, "true"),
])
def test_cryptpad_password(apply, env, allowed):
    apply(env)
    text = apply.text("cryptpad/sso.js")
    assert f"    cpPassword: {allowed},\n" in text
    assert "    forceCpPassword: false,\n" in text


def test_sso_values(apply):
    apply()
    text = apply.text("cryptpad/sso.js")
    assert "    enabled: true,\n" in text
    assert '        name: "example.org",\n' in text
    assert '        url: "https://cryptpad.example.org/dex",\n' in text
    assert "        client_id: 'cryptpad',\n" in text
    assert "        client_secret: process.env.CPAD_SSO_CLIENT_SECRET,\n" in text


def test_options_do_not_leak_into_each_other(apply):
    apply({"CRYPTPAD_LOCAL_ACCOUNTS": "yes", "CRYPTPAD_PASSWORD": "yes", "TRAEFIK_LETS_ENCRYPT": "True"})
    text = apply.text("cryptpad/sso.js")
    assert "    enforced: false,\n" in text
    assert "    cpPassword: true,\n" in text
    assert "rejectUnauthorized: true" in text
    apply({})
    text = apply.text("cryptpad/sso.js")
    assert "    enforced: true,\n" in text
    assert "    cpPassword: false,\n" in text
    assert "rejectUnauthorized: false" in text
