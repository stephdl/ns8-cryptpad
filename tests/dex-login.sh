#!/bin/bash
#
# Play the Dex LDAP form like a browser. Print the URL Dex redirects to after
# the password: the CryptPad callback on success, or the one-time code page
# when the module asks for one. Print nothing when Dex shows the form again.
#
set -e
host=$1 user=$2 pass=$3
jar=$(mktemp)
trap 'rm -f "$jar"' EXIT
curl_() { curl -s -k --max-time 20 --resolve "$host:443:127.0.0.1" -c "$jar" -b "$jar" "$@"; }

auth="https://$host/dex/auth?client_id=cryptpad&redirect_uri=https%3A%2F%2F$host%2Fssoauth&response_type=code&scope=openid&state=robot"
action=$(curl_ -L "$auth" | grep -o 'action="[^"]*"' | head -1 | sed -e 's/^action="//' -e 's/"$//' -e 's/&amp;/\&/g')
[ -n "$action" ] || { echo "no login form" >&2; exit 1; }

next=$(curl_ -o /dev/null -w '%{redirect_url}' --data-urlencode "login=$user" --data-urlencode "password=$pass" "https://$host$action")
# The approval step is skipped, but Dex still redirects through it
while [ -n "$next" ] && [[ "$next" != *"/ssoauth?"* ]] && [[ "$next" != *"/dex/mfa/"* ]]; do
    next=$(curl_ -o /dev/null -w '%{redirect_url}' "$next")
done
# Dex creates the pending secret when it shows the QR code
if [[ "$next" == *"/dex/mfa/"* ]]; then
    curl_ -o /dev/null "$next"
fi
echo "$next"
