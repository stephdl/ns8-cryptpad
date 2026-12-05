*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Keywords ***
Enable the forge
    # The module is published there, not in the default NS8 repositories
    ${rc} =    Execute Command
    ...    api-cli run add-repository --data '{"name":"stephdl","url":"${FORGE_URL}","status":true}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

*** Test Cases ***
Create the user domain
    Configure LDAP user domain

Check if cryptpad is installed correctly
    # The update scenario starts from the release published in the forge,
    # and moves it to the image under test once it holds data
    IF    '${SCENARIO}' == 'update'
        Enable the forge
        ${image} =    Set Variable    cryptpad
    ELSE
        ${image} =    Set Variable    ${IMAGE_URL}
    END
    ${output}  ${rc} =    Execute Command    add-module ${image} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Global Variable    ${module_id}    ${output.module_id}

Check if an unconfigured instance reads back empty
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${EMPTY}
    Should Not Be True    ${config}[has_route]

Check if cryptpad refuses an unknown user domain
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    ${rc} =    Execute Command
    ...    api-cli run module/${module_id}/configure-module --data '{"host":"${TEST_HOST}","sandbox_host":"${SANDBOX_HOST}","lets_encrypt":false,"user_domain":"missing.ns8-ci.test","access_group":"","office":false,"guest_creation":true,"guest_access":true}'
    ...    return_rc=True  return_stdout=False
    Should Not Be Equal As Integers    ${rc}  0

Check if cryptpad refuses the same host twice
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","sandbox_host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"","office":false,"guest_creation":true,"guest_access":true}
    ...    sandbox_host_must_differ

Check if cryptpad requires the guest options
    Skip If    '${SCENARIO}' == 'update'    the install scenario covers a fresh instance
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","sandbox_host":"${SANDBOX_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"","office":false}
    ...    required

Check if cryptpad can be configured
    Configure cryptpad
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${TEST_HOST}
    Should Be Equal    ${config}[sandbox_host]    ${SANDBOX_HOST}
    Should Be Equal    ${config}[user_domain]    ${user_domain}
    Should Not Be True    ${config}[lets_encrypt]
    Should Be True    ${config}[has_route]

Save data before the update
    Write marker    datastore    before-update
    ${secret} =    OIDC secret checksum
    Set Suite Variable    ${secret_before}    ${secret}
    ${config} =    Get configuration
    Set Suite Variable    ${config_before}    ${config}

Update cryptpad to the image under test
    Skip If    '${SCENARIO}' != 'update'    scenario is ${SCENARIO}, nothing to update
    ${rc} =    Execute Command
    ...    api-cli run update-module --data '{"force":true,"module_url":"${IMAGE_URL}","instances":["${module_id}"]}'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
    ${image} =    Module environment    IMAGE_URL
    Should Be Equal    ${image}    ${IMAGE_URL}

Check if the settings survive the update
    Skip If    '${SCENARIO}' != 'update'    scenario is ${SCENARIO}, nothing to update
    ${config} =    Get configuration
    # Only the keys the release had: a new release may add settings
    ${changed} =    Evaluate    [k for k, old, new in zip($config_before.keys(), $config_before.values(), map($config.get, $config_before)) if old != new]
    Should Be Empty    ${changed}

Check if the documents and the OIDC secret survive the update
    # Right after the writes in the install scenario, after the update in the other one
    ${out} =    Read marker    datastore
    Should Be Equal    ${out}    before-update
    ${secret} =    OIDC secret checksum
    Should Be Equal    ${secret}    ${secret_before}

Check if the containers are running
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running

Check if CryptPad and Dex answer on their routes
    Wait Until Keyword Succeeds    180 seconds    5 seconds    CryptPad answers on both hosts

Check if the routes send the HSTS header
    # An update keeps the old routes until the admin saves the settings again
    Skip If    '${SCENARIO}' == 'update'    the routes come from the published release
    FOR    ${url}    IN    https://${TEST_HOST}/    https://${SANDBOX_HOST}/    https://${TEST_HOST}/dex/.well-known/openid-configuration
        ${out} =    Execute Command    ${CURL} -o /dev/null -D - ${url}
        Should Match Regexp    ${out}    (?im)^strict-transport-security: max-age=63072000\\s*$
    END

Check if local registration is closed
    # SSO enforcement only hides the form: the decree makes the server refuse local accounts
    ${data} =    Volume path    data
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare grep -q '^\\["RESTRICT_REGISTRATION",\\[true\\]' ${data}/decrees/decree.ndjson
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
