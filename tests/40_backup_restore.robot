*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Keywords ***
Module environment
    [Arguments]    ${name}
    ${out} =    Execute Command    runagent -m ${module_id} printenv ${name}
    RETURN    ${out.strip()}

OIDC secret checksum
    ${out} =    Execute Command    runagent -m ${module_id} sha256sum secrets/oidc.env
    RETURN    ${out.split()}[0]

The restore has run
    # Without it the checks below would pass against the old instance
    Should Be True    ${restored}    the restore did not complete

*** Test Cases ***
Record the instance before the backup
    Configure cryptpad    access_group=g1    guest_creation=false
    ${datastore} =    Volume path    datastore
    ${rc} =    Execute Command    runagent -m ${module_id} podman unshare sh -c 'echo robot > ${datastore}/robot-marker'
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0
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
    ${found} =    Evaluate    [r['id'] for r in $repos['repositories'] if r['url'] == $url]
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
    Should Not Be True    ${config}[lets_encrypt]
    Should Be True    ${config}[has_route]

Check if the documents and the OIDC secret survive the restore
    [Setup]    The restore has run
    ${secret} =    OIDC secret checksum
    Should Be Equal    ${secret}    ${secret_sum}
    ${datastore} =    Volume path    datastore
    ${out} =    Execute Command    runagent -m ${module_id} podman unshare cat ${datastore}/robot-marker
    Should Be Equal    ${out}    robot

Check if the restored instance runs and signs in
    [Setup]    The restore has run
    Wait Until Keyword Succeeds    120 seconds    5 seconds    Containers are running
    Wait Until Keyword Succeeds    180 seconds    5 seconds    CryptPad answers on both hosts
    Dex login should succeed    u1
    Dex login should fail    u2

Remove the test backup
    Run task    cluster/remove-backup    {"id":${backup_id}}
    IF    ${repository_created}
        Run task    cluster/remove-backup-repository    {"id":"${repository}"}
    END
