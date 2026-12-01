*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Test Cases ***
Check if cryptpad is removed correctly
    ${rc} =    Execute Command    remove-module --no-preserve ${module_id}
    ...    return_rc=True  return_stdout=False
    Should Be Equal As Integers    ${rc}  0

Check if the routes are removed
    ${traefik} =    Execute Command    redis-cli get node/1/default_instance/traefik
    ${routes} =    Run task    module/${traefik.strip()}/list-routes    {"expand_list":false}
    Should Not Contain    ${routes}    ${module_id}
    Should Not Contain    ${routes}    ${module_id}-sandbox
    Should Not Contain    ${routes}    ${module_id}-dex

Remove the user domain
    Remove LDAP user domain
