*** Settings ***
Library    SSHLibrary
Resource    api.resource
Resource    ldap_providers.resource

*** Variables ***
# Nothing resolves these names: curl runs on the node and sends them to
# Traefik on 127.0.0.1, which serves a self-signed certificate.
${TEST_HOST}    cryptpad.ns8-ci.test
${SANDBOX_HOST}    cryptpad-sandbox.ns8-ci.test
${SCENARIO}    install
# The update scenario installs the release published in this forge
${FORGE_URL}    https://forge.de-labrusse.fr/ns8/updates/
${CURL}    curl -s -k --max-time 20 --resolve ${TEST_HOST}:443:127.0.0.1 --resolve ${SANDBOX_HOST}:443:127.0.0.1

*** Keywords ***
Configure cryptpad
    [Arguments]    ${access_group}=    ${guest_creation}=true    ${guest_access}=true
    ...    ${otp}=false    ${cryptpad_password}=false    ${local_accounts}=false
    Run task    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","sandbox_host":"${SANDBOX_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"${access_group}","office":false,"guest_creation":${guest_creation},"guest_access":${guest_access},"otp":${otp},"cryptpad_password":${cryptpad_password},"local_accounts":${local_accounts}}

Get configuration
    ${config} =    Run task    module/${module_id}/get-configuration    {}
    RETURN    ${config}

Containers are running
    ${out} =    Execute Command    runagent -m ${module_id} podman ps --format '{{.Names}} {{.Status}}'
    Should Match Regexp    ${out}    (?m)^cryptpad-app Up
    Should Match Regexp    ${out}    (?m)^dex-app Up

URL answers
    [Arguments]    ${url}    ${code}=200
    ${out} =    Execute Command    ${CURL} -o /dev/null -w '\%{http_code}' ${url}
    Should Be Equal    ${out}    ${code}

CryptPad answers on both hosts
    URL answers    https://${TEST_HOST}/
    URL answers    https://${SANDBOX_HOST}/
    URL answers    https://${TEST_HOST}/dex/.well-known/openid-configuration

Dex login
    [Documentation]    Return where Dex sends the browser after the password: the CryptPad callback with a code, or nothing on refusal.
    [Arguments]    ${user}    ${pass}=${password}
    Put File    ${CURDIR}/dex-login.sh    /tmp/dex-login.sh    mode=0700
    ${out} =    Execute Command    /tmp/dex-login.sh ${TEST_HOST} ${user} '${pass}'
    RETURN    ${out}

Dex login should succeed
    [Arguments]    ${user}
    ${out} =    Dex login    ${user}
    Should Start With    ${out}    https://${TEST_HOST}/ssoauth?code=

Dex login should fail
    [Arguments]    ${user}    ${pass}=${password}
    ${out} =    Dex login    ${user}    ${pass}
    Should Not Contain    ${out}    /ssoauth?code=

Dex login should ask for a code
    [Arguments]    ${user}
    ${out} =    Dex login    ${user}
    Should Contain    ${out}    /dex/mfa/totp

Dex login with a code should succeed
    [Documentation]    Answer the one-time code page with the code computed from the user secret.
    [Arguments]    ${user}
    Put File    ${CURDIR}/dex-login.sh    /tmp/dex-login.sh    mode=0700
    ${out} =    Execute Command    /tmp/dex-login.sh ${TEST_HOST} ${user} '${password}' ${module_id}
    Should Start With    ${out}    https://${TEST_HOST}/ssoauth?code=

Dex TOTP secret
    [Documentation]    Return the TOTP secret URI of a user, empty when none is set up.
    [Arguments]    ${user}
    ${secrets} =    Dex MFA secrets    ${user}
    ${data} =    Evaluate    json.loads($secrets or '{}')    modules=json
    IF    'totp' not in $data    RETURN    ${EMPTY}
    Should Be True    ${data}[totp][confirmed]    the one-time code of ${user} is not confirmed
    RETURN    ${data}[totp][secret]

Served API config
    # configure-module restarts CryptPad, Traefik answers Bad Gateway meanwhile
    ${out} =    Wait Until Keyword Succeeds    180 seconds    5 seconds    API config is served
    RETURN    ${out}

API config is served
    ${out} =    Execute Command    ${CURL} -f https://${TEST_HOST}/api/config
    # enforceMFA shows only once a decree set it: wait on the registration decree instead
    Should Contain    ${out}    "restrictRegistration": true
    RETURN    ${out}

Restore the module environment
    Execute Command    runagent -m ${module_id} mv environment.robot environment
    Configure cryptpad

Dex is listening
    # Only the logs of the running container: an older start may have listened too
    ${out} =    Execute Command    runagent -m ${module_id} sh -c 'podman logs dex-app 2>&1'
    Should Contain    ${out}    listening on
    Should Not Contain    ${out}    level=ERROR

Dex MFA secrets
    [Arguments]    ${user}
    ${path} =    Volume path    dex-data
    # Dex writes the column as a blob, the reset action as text
    ${out} =    Execute Command    runagent -m ${module_id} podman unshare python3 -I -c 'import sqlite3,sys; v = sqlite3.connect(sys.argv[1] + "/dex.db").execute("select mfa_secrets from user_identity where user_id = ?", (sys.argv[2],)).fetchone()[0]; print(v.decode() if isinstance(v, bytes) else v)' ${path} ${user}
    RETURN    ${out.strip()}

App config is served
    ${out} =    Execute Command    ${CURL} -f https://${TEST_HOST}/customize/application_config.js
    Should Contain    ${out}    AppConfig
    RETURN    ${out}

Served app config
    # configure-module restarts CryptPad, Traefik answers Bad Gateway meanwhile
    ${out} =    Wait Until Keyword Succeeds    180 seconds    5 seconds    App config is served
    RETURN    ${out}

Volume path
    [Arguments]    ${volume}
    # A volume on an additional disk keeps its data at the device path
    ${device} =    Execute Command    runagent -m ${module_id} podman volume inspect --format '{{index .Options "device"}}' ${volume}
    ${out} =    Execute Command    runagent -m ${module_id} podman volume inspect --format '{{.Mountpoint}}' ${volume}
    IF    $device.strip()    RETURN    ${device.strip()}
    RETURN    ${out.strip()}

Module environment
    [Arguments]    ${name}
    ${out} =    Execute Command    runagent -m ${module_id} printenv ${name}
    RETURN    ${out.strip()}

OIDC secret checksum
    ${out} =    Execute Command    runagent -m ${module_id} sha256sum secrets/oidc.env
    RETURN    ${out.split()}[0]

Write marker
    [Arguments]    ${volume}    ${text}
    ${path} =    Volume path    ${volume}
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare sh -c 'echo ${text} > ${path}/robot-marker'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Read marker
    [Arguments]    ${volume}
    ${path} =    Volume path    ${volume}
    ${out} =    Execute Command    runagent -m ${module_id} podman unshare cat ${path}/robot-marker
    RETURN    ${out}
