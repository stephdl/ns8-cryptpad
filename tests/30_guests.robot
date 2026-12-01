*** Settings ***
Library    SSHLibrary
Resource    cryptpad.resource

*** Test Cases ***
Check if guests are allowed by default
    ${js} =    Served app config
    Should Contain    ${js}    AppConfig.disableAnonymousPadCreation = false;
    Should Contain    ${js}    if (false) {

Check if guests can be kept from creating documents
    Configure cryptpad    guest_creation=false
    ${js} =    Served app config
    Should Contain    ${js}    AppConfig.disableAnonymousPadCreation = true;
    Should Contain    ${js}    AppConfig.disableAnonymousStore = true;
    ${config} =    Get configuration
    Should Not Be True    ${config}[guest_creation]

Check if guests can be kept out
    Configure cryptpad    guest_access=false
    ${js} =    Served app config
    Should Contain    ${js}    if (true) {
    ${config} =    Get configuration
    Should Not Be True    ${config}[guest_access]

Allow guests again
    Configure cryptpad
    ${js} =    Served app config
    Should Contain    ${js}    if (false) {
