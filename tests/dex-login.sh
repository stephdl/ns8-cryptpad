#!/bin/bash
#
# Play the Dex LDAP form like a browser. Print the URL Dex redirects to after
# the password: the CryptPad callback on success, or the one-time code page
# when the module asks for one. Print nothing when Dex shows the form again.
#
# With a module id as fourth argument, answer the one-time code page too: read
# the user secret in the Dex database of that module and post the current code.
#
set -e
host=$1 user=$2 pass=$3 module=$4
jar=$(mktemp)
trap 'rm -f "$jar"' EXIT
curl_() { curl -s -k --max-time 20 --resolve "$host:443:127.0.0.1" -c "$jar" -b "$jar" "$@"; }

follow() {
    local next=$1
    # The approval step is skipped, but Dex still redirects through it
    while [ -n "$next" ] && [[ "$next" != *"/ssoauth?"* ]] && [[ "$next" != *"/dex/mfa/"* ]]; do
        next=$(curl_ -o /dev/null -w '%{redirect_url}' "$next")
    done
    echo "$next"
}

auth="https://$host/dex/auth?client_id=cryptpad&redirect_uri=https%3A%2F%2F$host%2Fssoauth&response_type=code&scope=openid&state=robot"
action=$(curl_ -L "$auth" | grep -o 'action="[^"]*"' | head -1 | sed -e 's/^action="//' -e 's/"$//' -e 's/&amp;/\&/g')
[ -n "$action" ] || { echo "no login form" >&2; exit 1; }

next=$(follow "$(curl_ -o /dev/null -w '%{redirect_url}' --data-urlencode "login=$user" --data-urlencode "password=$pass" "https://$host$action")")
if [[ "$next" != *"/dex/mfa/"* ]]; then
    echo "$next"
    exit 0
fi

# Dex creates the pending secret when it shows the QR code
page=$(curl_ "$next")
if [ -z "$module" ]; then
    echo "$next"
    exit 0
fi

form=$(grep -o '<form[^>]*action="[^"]*"' <<<"$page" | head -1 | sed -e 's/.*action="//' -e 's/"$//' -e 's/&amp;/\&/g')
[ -n "$form" ] || { echo "no code form" >&2; exit 1; }

# A volume on an additional disk keeps its data at the device path
path=$(runagent -m "$module" podman volume inspect --format '{{index .Options "device"}}' dex-data)
[ -n "$path" ] || path=$(runagent -m "$module" podman volume inspect --format '{{.Mountpoint}}' dex-data)
secret=$(runagent -m "$module" podman unshare python3 -I -c '
import json, sqlite3, sys
row = sqlite3.connect(sys.argv[1] + "/dex.db").execute(
    "SELECT mfa_secrets FROM user_identity WHERE user_id = ?", (sys.argv[2],)).fetchone()
print(json.loads(row[0])["totp"]["secret"])' "$path" "$user" | grep -oE 'secret=[A-Z2-7]+' | cut -d= -f2)
[ -n "$secret" ] || { echo "no secret for $user" >&2; exit 1; }

# Dex refuses a code twice: start each sign-in in a new 30 seconds window
sleep $((31 - $(date +%s) % 30))
code=$(python3 -I -c '
import base64, hashlib, hmac, struct, sys, time
s = sys.argv[1]
key = base64.b32decode(s + "=" * (-len(s) % 8))
h = hmac.new(key, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
o = h[-1] & 15
print("%06d" % ((struct.unpack(">I", h[o:o + 4])[0] & 0x7fffffff) % 1000000))' "$secret")

follow "$(curl_ -o /dev/null -w '%{redirect_url}' --data-urlencode "totp=$code" "https://$host$form")"
