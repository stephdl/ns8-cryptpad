*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Test Cases ***
Check if the security options are off by default
    ${config} =    Get configuration
    Should Not Be True    ${config}[otp]
    Should Not Be True    ${config}[cryptpad_password]
    Should Not Be True    ${config}[local_accounts]
    ${api} =    Served API config
    Should Contain    ${api}    "force": 1
    Should Contain    ${api}    "password": 0

Check if a one-time code is asked after the password
    Configure cryptpad    otp=true
    Wait Until Keyword Succeeds    60 seconds    5 seconds    Dex login should ask for a code    u1
    ${config} =    Get configuration
    Should Be True    ${config}[otp]

Check if the one-time code of a user can be reset
    # The first sign-in above created a pending secret for u1
    ${secrets} =    Dex MFA secrets    u1
    Should Contain    ${secrets}    totp
    Run task    module/${module_id}/reset-otp    {"user":"u1"}    decode_json=${FALSE}
    ${secrets} =    Dex MFA secrets    u1
    Should Be Equal    ${secrets}    {}
    Task should fail validation    module/${module_id}/reset-otp    {"user":"nobody"}    otp_user_not_found

Check if users can add a CryptPad password and invited accounts are allowed
    Configure cryptpad    cryptpad_password=true    local_accounts=true
    ${api} =    Served API config
    Should Contain    ${api}    "force": 0
    Should Contain    ${api}    "password": 1
    # Only invitation links create accounts
    Should Contain    ${api}    "restrictRegistration": true
    Dex login should succeed    u1

Check if forced two-factor authentication is cancelled at start
    ${path} =    Volume path    data
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare sh -c 'echo "[\\"ENFORCE_MFA\\",[true],\\"\\",1]" >> ${path}/decrees/decree.ndjson'
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0
    ${last} =    Execute Command    runagent -m ${module_id} podman unshare tail -n 1 ${path}/decrees/decree.ndjson
    Should Start With    ${last}    ["ENFORCE_MFA",[true]
    Execute Command    runagent -m ${module_id} systemctl --user restart cryptpad-app
    ${api} =    Served API config
    Should Contain    ${api}    "enforceMFA": false
    ${last} =    Execute Command    runagent -m ${module_id} podman unshare tail -n 1 ${path}/decrees/decree.ndjson
    Should Start With    ${last}    ["ENFORCE_MFA",[false]

Turn the security options off again
    Configure cryptpad
    ${api} =    Served API config
    Should Contain    ${api}    "force": 1
    Dex login should succeed    u1
