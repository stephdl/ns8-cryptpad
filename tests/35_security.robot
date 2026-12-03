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

Check if a user signs in with the one-time code
    # The first sign-in sets the code up, the second one only asks for it
    Dex login with a code should succeed    u1
    ${secret} =    Dex TOTP secret    u1
    Should Not Be Empty    ${secret}
    Dex login with a code should succeed    u1
    ${again} =    Dex TOTP secret    u1
    Should Be Equal    ${again}    ${secret}

Check if the CryptPad image hides the two-factor block of SSO accounts
    # A new CryptPad version can move the code the Containerfile patches
    ${rc} =    Execute Command    runagent -m ${module_id} podman exec cryptpad-app grep -q "ApiConfig.sso.password === 0) { return void cb(false); }" www/settings/inner.js
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Check if the admin panel still matches the CSS that hides forced two-factor
    # application_config.js hides .cp-sidebarlayout-element[data-item="forcemfa"]:
    # if a new CryptPad renames the key or the class, the switch shows up again
    ${rc} =    Execute Command    runagent -m ${module_id} podman exec cryptpad-app grep -q "key: 'forcemfa'" www/admin/inner.js
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0    the forcemfa key moved in www/admin/inner.js
    ${rc} =    Execute Command    runagent -m ${module_id} podman exec cryptpad-app grep -q "div.cp-sidebarlayout-element" www/common/inner/sidebar-layout.js
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0    the sidebar item class moved
    ${rc} =    Execute Command    runagent -m ${module_id} podman exec cryptpad-app grep -q "'data-item': key" www/common/inner/sidebar-layout.js
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0    the sidebar item no longer carries data-item
    ${js} =    Served app config
    Should Contain    ${js}    data-item="forcemfa"

Check if Dex starts without a user domain while the one-time code is off
    [Teardown]    Restore the module environment
    # The kept Dex configuration must drop its mfa section with DEX_SESSIONS_ENABLED
    Execute Command    runagent -m ${module_id} cp environment environment.robot
    Execute Command    runagent -m ${module_id} sed -i -e 's/^USER_DOMAIN=.*/USER_DOMAIN=gone.test/' -e 's/^DEX_OTP=.*/DEX_OTP=no/' environment
    ${rc} =    Execute Command    runagent -m ${module_id} cryptpad-apply-config
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0
    ${mfa} =    Execute Command    runagent -m ${module_id} grep -c '"mfa"' dex/config.yaml
    Should Be Equal    ${mfa}    0
    # Dex exits at once on a bad configuration, so a listening server means it read it
    Wait Until Keyword Succeeds    60 seconds    5 seconds    Dex is listening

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
