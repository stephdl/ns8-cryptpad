*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Keywords ***
The restore has run
    # Without it the checks below would pass against the old instance
    Should Be True    ${restored}    the restore did not complete

Remove the clone
    # Two instances on the same host names would disturb the next suites
    ${clone_id} =    Get Variable Value    ${clone_id}    ${EMPTY}
    IF    '${clone_id}' != ''
        Execute Command    remove-module --no-preserve ${clone_id}
    END

*** Test Cases ***
Record the instance before the backup
    Configure cryptpad    access_group=g1    guest_creation=false    otp=true
    # u1 sets up a one-time code: the restore must keep it, or anyone with the
    # password could set up their own
    Wait Until Keyword Succeeds    60 seconds    5 seconds    Dex login with a code should succeed    u1
    ${totp} =    Dex TOTP secret    u1
    Should Not Be Empty    ${totp}
    Set Suite Variable    ${totp_secret}    ${totp}
    Write marker    datastore    robot
    # dex-data holds the one-time code secrets and is backed up, customize is not
    Write marker    dex-data    robot
    Write marker    customize    robot
    ${secret} =    OIDC secret checksum
    ${uuid} =    Module environment    MODULE_UUID
    ${node} =    Module environment    NODE_ID
    Set Suite Variable    ${secret_sum}    ${secret}
    Set Suite Variable    ${module_uuid}    ${uuid}
    Set Suite Variable    ${module_node}    ${node}
    Set Suite Variable    ${old_module_id}    ${module_id}
    Set Suite Variable    ${restored}    ${FALSE}

Use the node local backup repository
    # A repository URL must be unique: reuse the node's one if it exists
    ${ip} =    Execute Command    redis-cli hget node/${module_node}/vpn ip_address
    ${url} =    Set Variable    webdav:http://${ip.strip()}:4694
    ${repos} =    Run task    cluster/list-backup-repositories    {}
    ${found} =    Evaluate    [r['id'] for r in $repos['repositories'] if r['url'] == '${url}']
    IF    ${found}
        Set Suite Variable    ${repository}    ${found}[0]
        Set Suite Variable    ${repository_created}    ${FALSE}
    ELSE
        ${out} =    Run task    cluster/add-backup-repository
        ...    {"provider":"cluster","name":"cryptpad-test","url":"${url}","password":"","parameters":{}}
        Set Suite Variable    ${repository}    ${out}[id]
        Set Suite Variable    ${repository_created}    ${TRUE}
    END

Back up cryptpad
    # run-backup skips a disabled backup, so enable it on a far schedule
    ${bid} =    Run task    cluster/add-backup
    ...    {"name":"cryptpad-test","instances":["${module_id}"],"repository":"${repository}","schedule":"*-12-31 03:17:00","retention":1,"enabled":true}
    Set Suite Variable    ${backup_id}    ${bid}
    Run task    cluster/run-backup    {"id":${backup_id}}
    ${snapshots} =    Run task    cluster/read-backup-snapshots
    ...    {"repository":"${repository}","path":"cryptpad/${module_uuid}"}
    Should Not Be Empty    ${snapshots}
    Set Suite Variable    ${snapshot}    ${snapshots}[-1][id]

Restore cryptpad in place
    ${out} =    Run task    cluster/restore-module
    ...    {"repository":"${repository}","path":"cryptpad/${module_uuid}","snapshot":"${snapshot}","node":${module_node},"replace":true}
    Should Be Equal    ${out}[module_uuid]    ${module_uuid}
    Should Not Be Equal    ${out}[module_id]    ${old_module_id}
    Set Global Variable    ${module_id}    ${out}[module_id]
    Set Suite Variable    ${restored}    ${TRUE}
    ${rc} =    Execute Command    runagent -m ${old_module_id} true
    ...    return_rc=True    return_stdout=False
    Should Not Be Equal As Integers    ${rc}    0    ${old_module_id} must be gone after a replace

Check if the settings survive the restore
    [Setup]    The restore has run
    ${config} =    Get configuration
    Should Be Equal    ${config}[host]    ${TEST_HOST}
    Should Be Equal    ${config}[access_group]    g1
    Should Not Be True    ${config}[guest_creation]
    Should Be True    ${config}[otp]
    Should Not Be True    ${config}[lets_encrypt]
    Should Be True    ${config}[has_route]

Check if the documents and the OIDC secret survive the restore
    [Setup]    The restore has run
    ${secret} =    OIDC secret checksum
    Should Be Equal    ${secret}    ${secret_sum}
    ${out} =    Read marker    datastore
    Should Be Equal    ${out}    robot
    ${totp} =    Dex TOTP secret    u1
    Should Be Equal    ${totp}    ${totp_secret}

Check if the one-time code secrets are kept and the rebuilt files are left out
    [Setup]    The restore has run
    ${out} =    Read marker    dex-data
    Should Be Equal    ${out}    robot
    ${out} =    Read marker    customize
    Should Not Contain    ${out}    robot

Check if the restored instance runs and signs in
    [Setup]    The restore has run
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    CryptPad answers on both hosts
    Dex login with a code should succeed    u1
    Dex login should fail    u2

Clone cryptpad next to its source
    [Setup]    The restore has run
    # The source may have a certificate: the clone must not ask for one
    ${out} =    Run task    cluster/clone-module    {"module":"${module_id}","node":${module_node},"replace":false}
    Set Suite Variable    ${clone_id}    ${out}[module_id]
    ${source} =    Get configuration
    ${clone} =    Run task    module/${clone_id}/get-configuration    {}
    Should Be Equal    ${clone}    ${source}
    Should Not Be True    ${clone}[lets_encrypt]
    ${out} =    Execute Command    runagent -m ${clone_id} podman ps --format '{{.Names}} {{.Status}}'
    Should Match Regexp    ${out}    (?m)^cryptpad-app Up
    Should Match Regexp    ${out}    (?m)^dex-app Up
    [Teardown]    Remove the clone

Remove the test backup
    Run task    cluster/remove-backup    {"id":${backup_id}}
    IF    ${repository_created}
        Run task    cluster/remove-backup-repository    {"id":"${repository}"}
    END
