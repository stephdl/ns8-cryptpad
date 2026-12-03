# ns8-cryptpad

[CryptPad](https://cryptpad.org) for [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad is an encrypted collaborative office suite: documents, sheets, presentations, kanban,
forms, whiteboard. Optional Euro-Office editors open Word, Excel and PowerPoint files.

People sign in with their NS8 user domain account. When an administrator resets a password in
the user domain, the user keeps all their documents. Local CryptPad accounts are refused.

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

- [Admin guide](docs/admin-guide.md): install, configure, guests, CryptPad administrators,
  backup and restore, troubleshooting.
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

Three optional booleans harden the accounts: `otp` (one-time code in Dex), `cryptpad_password`
(users may add a CryptPad password) and `local_accounts` (invitation links). They are off by
default. See [Account security](docs/admin-guide.md#account-security).

Create the DNS records before the first save with Let's Encrypt. A failed request is cached
as `NXDOMAIN` by public resolvers for up to 30 minutes. Let's Encrypt also blocks a host
name for an hour after 5 failed requests.

The server keeps a key seed for every account, so a password reset keeps the documents. The
other side: the operator of the server can technically read the documents. The data is
encrypted at rest, but it is not end-to-end encrypted against the server operator. Tell your
users, or turn on `cryptpad_password` so they can add a CryptPad password.

## Known limits

- Browsers need a trusted certificate on both host names. With a self-signed certificate,
  the drive stays on "Load drive" in Chrome.
- Dex needs the `displayName` attribute. The built-in `Administrator` account of a Samba
  domain has none and cannot sign in. Use a regular account.
- The guest options act in the browser only. A modified client can still store data on the
  server.
- Euro-Office downloads several hundred MB on the first start after it is turned on.

## Testing

The Robot Framework tests in [tests/](tests/) run in CI on a fresh NS8 node. They install the
module, check that an unknown user domain is refused, read the configuration back, then remove
the module. Sign-in, documents and Let's Encrypt are not covered: they need a public DNS name
and a user domain. Test them by hand on a node.

Run the suite against your own node with:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```
