# ns8-cryptpad

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

[CryptPad](https://cryptpad.org) for [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad is an encrypted collaborative office suite: documents, sheets, presentations, kanban,
forms, whiteboard. Optional Euro-Office editors open Word, Excel and PowerPoint files.

People sign in with their NS8 user domain account. When an administrator resets a password in
the user domain, the user keeps all their documents. Options add a one-time code, a CryptPad
password, or accounts by invitation for people outside the user domain: see
[Account security](#account-security).

```mermaid
flowchart LR
    B[Browser] -- "https://host/" --> T["Traefik :443"]
    B -- "https://sandbox_host/" --> T
    subgraph NS8["NS8 node"]
        T --> C["cryptpad-app<br/>CryptPad + SSO plugin"]
        T -- "/dex" --> D["dex-app<br/>OpenID Connect"]
        C -- "OIDC" --> D
        D -- "LDAP" --> L["ldapproxy<br/>user domain"]
        C --- V[("documents and key seeds<br/>in the module backup")]
    end
```

CryptPad needs two host names that point to the node. The main one serves the app and the
key material. The sandbox one serves the editors in isolated frames.

## Documentation

- [Admin guide](docs/admin-guide.md): install, configure, guests, account security, CryptPad
  administrators, backup and restore, troubleshooting.
- [User guide](docs/user-guide.md): for the people who use CryptPad. Sign in, share, what
  happens without an account.
- [Architecture](docs/architecture.md): sign-in flow, key seeds, containers, units, actions.

## Quick start

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

The documents can go on an additional disk of the node, chosen at install: see the
[Admin guide](docs/admin-guide.md#additional-disk).

The command prints the instance name, for example `cryptpad1`. Create a DNS record for both
host names first, then fill in the Settings page, or:

```sh
api-cli run module/cryptpad1/configure-module --data '{"host": "cryptpad.example.org", "sandbox_host": "cryptpad-sandbox.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "office": false, "guest_creation": true, "guest_access": true}'
```

Create the DNS records before the first save with Let's Encrypt. A failed request is cached
as `NXDOMAIN` by public resolvers for up to 30 minutes. Let's Encrypt also blocks a host
name for an hour after 5 failed requests.

The server keeps a key seed for every account, so a password reset keeps the documents. The
other side: the operator of the server can technically read the documents. The data is
encrypted at rest, but it is not end-to-end encrypted against the server operator. Tell your
users, or turn on **CryptPad password** so they can add one.

## Account security

Three options on the **Security** page of the module. They are off by default and work
together. In `configure-module` they are the optional booleans `otp`, `cryptpad_password` and
`local_accounts`.

| Option | What it does | If the password or phone is lost |
| --- | --- | --- |
| One-time code | Dex asks for a code from an authenticator app after the directory password. The QR code shows at the next sign-in. | Reset the code on the **Security** page. Documents are kept. |
| CryptPad password | Users of the user domain may add a CryptPad password: new users are offered it at their first sign-in, existing users set it in CryptPad **Settings**, **Security & Privacy**, with "Current password" left empty. The server can then no longer read their documents. | A lost CryptPad password loses the documents. Nobody can reset it. |
| Invited accounts | A CryptPad administrator creates single-use invitation links in **Administration**, **User directory**, for people outside the user domain. Open registration stays closed. | A lost password loses the documents. |

There are two kinds of two-factor authentication, with two codes in the authenticator app:

- **One-time code of Dex**: asked by the sign-in page, for accounts of the user domain. The
  reset on the **Security** page, or
  `api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'`, only clears this one.
- **CryptPad two-factor**: turned on by each user in CryptPad **Settings**, **Security &
  Privacy**. It asks for the CryptPad password, so it suits invited accounts. With **CryptPad
  password** off, it is hidden for accounts of the user domain. With it on, they see it, but
  must set their CryptPad password first, or it answers "Invalid username or password".

A user of the user domain who has a CryptPad password can turn on both: they then enter the
Dex code at the sign-in page and the CryptPad code after their CryptPad password. The Dex code
alone is usually enough.

To remove the CryptPad two-factor of a user who lost their app:

1. The user opens `https://<host>/recovery/`, enters their user name and password, then the
   recovery code CryptPad showed once when they turned two-factor on.
2. Without the recovery code, they click **Forgot recovery code** on the same page and send
   the text it shows to a CryptPad administrator.
3. The administrator opens **Administration**, **Database**, pastes that text in **2FA
   Recovery**, clicks **Disable 2FA for this account**, then **Disable** and **Are you sure?**
   within 3 seconds.

The CryptPad admin switch that forces two-factor for everyone is hidden: it would lock out the
accounts without a CryptPad password, administrators included. If it was set anyway, restart
the module from the Status page and it is cancelled.

Turning **CryptPad password** off does not remove the passwords already set. Turning
**Invited accounts** off hides the form, but invited people can still sign in from
`https://<host>/login/#standard-login`.

The email field of the user domain is not needed. Dex builds an address from the display name
and the domain. CryptPad does not use it.

More details in the [Admin guide](docs/admin-guide.md#account-security).

## Known limits

- Browsers need a trusted certificate on both host names. With a self-signed certificate,
  the drive stays on "Load drive" in Chrome.
- Dex needs the `displayName` attribute. The built-in `Administrator` account of a Samba
  domain has none and cannot sign in. Use a regular account.
- The guest options act in the browser only. A modified client can still store data on the
  server. The same goes for the hidden two-factor switches of CryptPad.
- `reset-otp` needs the exact login name, with the same case, of a user who signed in once.
- Euro-Office downloads several hundred MB on the first start after it is turned on.

## Testing

The Robot Framework tests in [tests/](tests/) run in CI on a fresh NS8 node. They install the
module, check that an unknown user domain is refused, read the configuration back, check the
account security options and `reset-otp`, then remove the module. Documents and Let's Encrypt
are not covered: they need a public DNS name. Test them by hand on a node.

Run the suite against your own node with:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```

The unit tests in [tests/unit/](tests/unit/) check who may sign in, on OpenLDAP and Active Directory, and the files that the module writes for Dex and CryptPad. They need only podman and run on Python 3.11 and 3.13, like the NS8 core:

```sh
tests/unit/run.sh
```

## Translations

The UI is translated into English, French, Italian, German, Spanish, Portuguese, Brazilian
Portuguese and Basque, in `ui/public/i18n/<lang>/translation.json`. This README and the pages
of `docs/` are translated into French, Spanish, Italian and German, in `README.<lang>.md` and
`docs/<lang>/`.
