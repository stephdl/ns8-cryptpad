*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Test Cases ***
Create the user domain
    Configure LDAP user domain

Check if cryptpad is installed correctly
    ${output}  ${rc} =    Execute Command    add-module ${IMAGE_URL} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}  0
    &{output} =    Evaluate    ${output}
    Set Global Variable    ${module_id}    ${output.module_id}

Check if an unconfigured instance reads back empty
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${EMPTY}
    Should Not Be True    ${config}[has_route]

Check if cryptpad refuses an unknown user domain
    ${rc} =    Execute Command
    ...    api-cli run module/${module_id}/configure-module --data '{"host":"${TEST_HOST}","sandbox_host":"${SANDBOX_HOST}","lets_encrypt":false,"user_domain":"missing.ns8-ci.test","access_group":"","office":false,"guest_creation":true,"guest_access":true}'
    ...    return_rc=True  return_stdout=False
    Should Not Be Equal As Integers    ${rc}  0

Check if cryptpad refuses the same host twice
    Task should fail validation    module/${module_id}/configure-module
    ...    {"host":"${TEST_HOST}","sandbox_host":"${TEST_HOST}","lets_encrypt":false,"user_domain":"${user_domain}","access_group":"","office":false,"guest_creation":true,"guest_access":true}
    ...    sandbox_host_must_differ

Check if cryptpad requires the guest options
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

Check if the containers are running
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running

Check if CryptPad and Dex answer on their routes
    Wait Until Keyword Succeeds    180 seconds    5 seconds    CryptPad answers on both hosts

Check if local registration is closed
    # SSO enforcement only hides the form: the decree makes the server refuse local accounts
    ${data} =    Volume path    data
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare grep -q '^\\["RESTRICT_REGISTRATION",\\[true\\]' ${data}/decrees/decree.ndjson
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
