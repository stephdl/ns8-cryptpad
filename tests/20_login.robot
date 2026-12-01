*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Test Cases ***
Check if a domain user can sign in
    Dex login should succeed    u1
    Dex login should succeed    u2

Check if a wrong password is refused
    Dex login should fail    u1    wrong-password

Check if the access group keeps other users out
    Configure cryptpad    access_group=g1
    Dex login should succeed    u1
    Dex login should fail    u2

Check if a missing access group keeps everybody out
    Configure cryptpad    access_group=no-such-group
    Dex login should fail    u1

Remove the access group
    Configure cryptpad
    Dex login should succeed    u2
