# ns8-cryptpad

[CryptPad](https://cryptpad.org) for NethServer 8: an encrypted collaborative office suite with documents, sheets, kanban, forms and whiteboard.

People sign in with their NS8 user domain account. When an administrator resets a password in the user domain, the user keeps all their documents.

## How sign-in works

The module runs three containers in one rootless pod:

- `cryptpad-app`: the official CryptPad image with the official [SSO plugin](https://github.com/cryptpad/sso) added.
- `dex-app`: [Dex](https://dexidp.io), an OpenID Connect provider wired to the NS8 user domain through ldapproxy.

CryptPad is configured for SSO only (`enforced: true`, `cpPassword: false`). On the first sign-in the server creates a random key seed for the account and keeps it. The browser derives the account keys from that seed, not from the password. So a password change in the user domain does not change the keys, and the documents stay readable.

The other side of this choice: an administrator of the server can technically read the documents, because the seeds are stored on it. The data stays encrypted at rest, but it is not end-to-end encrypted against the server operator. Tell your users.

Local CryptPad accounts and registration are disabled.

## Install

```
add-module ghcr.io/stephdl/cryptpad:latest 1
```

## Configure

CryptPad needs two host names, both pointing to the node: the main one, and a sandbox one that isolates the document content.

```
api-cli run module/cryptpad1/configure-module --data - <<EOF
{
  "host": "cryptpad.example.org",
  "sandbox_host": "cryptpad-sandbox.example.org",
  "lets_encrypt": true,
  "user_domain": "example.org",
  "access_group": "",
  "office": false,
  "admin_keys": []
}
EOF
```

- `host`: main host name. Dex is served on `https://<host>/dex`.
- `sandbox_host`: second host name, must differ from `host`.
- `lets_encrypt`: request Let's Encrypt certificates for both names. Browsers need a trusted certificate on both names: CryptPad opens its websocket from a shared worker, and Chrome does not apply a certificate exception there, so with a self-signed certificate the drive stays on "Load drive". Without Let's Encrypt, upload a trusted certificate in TLS certificates. The CryptPad server itself skips the certificate check when it calls Dex, so only browsers are affected.
- `user_domain`: the NS8 user domain used to sign in. Required.
- `access_group`: optional. Only members of this group can sign in. An empty value lets every user of the domain in. Membership is refreshed every 15 minutes. If the group cannot be read, the last known members are kept. If the group does not exist, nobody can sign in.
- `admin_keys`: optional list of CryptPad public signing keys that get the admin panel.
- `office`: download the Euro-Office editors (Word, Excel and PowerPoint formats). This accepts the Euro-Office and ONLYOFFICE licenses. The files are downloaded on the next start and kept in the `office-dist` volume.
- `guest_access`: optional, `true` by default. When `false`, every app asks to sign in, even when opened from a shared link. Documents can no longer be shared with people outside the user domain.
- `guest_creation`: optional, `true` by default. When `false`, people who are not signed in cannot create documents or keep them in their browser drive. They can still open and edit documents shared with them.

CryptPad applies `guest_access` and `guest_creation` in the browser only. A modified client can still store data on the server. The module writes them in `/cryptpad/customize/application_config.js`.

## Instance administrator

CryptPad grants its admin panel to the public signing keys listed in `admin_keys`. A key exists only after the user's first sign-in. The user opens Settings in CryptPad, copies the public signing key, and an administrator pastes it in the module Settings, one per line. The full `[user@host/key=]` form and the bare 44 character key are both accepted. The keys are kept in the module environment and in the backup.

## Registration

Only accounts created through the user domain sign-in can exist. CryptPad's SSO enforcement only hides the password form, so the module also writes the `RESTRICT_REGISTRATION` decree: the server refuses accounts with a local password.

## Backup

The backup includes `state/secrets/oidc.env` and the volumes `blob`, `block`, `data` and `datastore`. The `data` volume holds the key seeds of the accounts: without it, nobody can open their documents again.

Not backed up: `dex-data` (Dex sessions and signing keys, recreated at start), `customize` (rebuilt at each start), `office-dist` and `office-conf` (downloaded again).

On restore, Let's Encrypt is turned off: enable it again in Settings. If the user domain does not exist on the target cluster, the module is not configured and asks for a user domain in Settings.

## Clone

A copy keeps the host names of its source and has no web route. Set new host names in Settings.

A move keeps the host names. On restore and move, Let's Encrypt is turned off because the certificate may not exist on the target node: enable it again in Settings.

## Uninstall

```
remove-module --no-preserve cryptpad1
```

## Testing

Test the module with the `test-module.sh` script:

```
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```
