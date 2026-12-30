# Architecture

**English** · [Français](fr/architecture.md) · [Español](es/architecture.md) · [Italiano](it/architecture.md) · [Deutsch](de/architecture.md)

This page is for developers and for administrators who debug the module.

## Network

The module asks for three TCP ports, read from `TCP_PORTS` each time: a clone or a restore
gets new ones. Traefik publishes three routes:

| Route | Host | Target |
| --- | --- | --- |
| `<module_id>` | main host | CryptPad main port |
| `<module_id>-sandbox` | sandbox host | CryptPad sandbox port |
| `<module_id>-dex` | main host, path `/dex` | Dex |

All routes redirect HTTP to HTTPS. CryptPad needs HTTPS on both origins.

## Components

One rootless pod runs two containers, plus the pod infra container:

- `cryptpad-app`: the official CryptPad image with the official
  [SSO plugin](https://github.com/cryptpad/sso) added, see `cryptpad-app/Containerfile`.
- `dex-app`: [Dex](https://dexidp.io), an OpenID Connect provider wired to the NS8 user domain
  through ldapproxy.

### Systemd units

| Unit | Role |
| --- | --- |
| `cryptpad.service` | The pod. |
| `cryptpad-app.service` | CryptPad. Prepares the volumes and the `RESTRICT_REGISTRATION` decree before start. |
| `dex-app.service` | Dex. |
| `cryptpad-ldap-group.timer` | Runs `cryptpad-apply-config` every 15 minutes to refresh the access group. |

`configure-module` enables and restarts the pod and both containers by name.

## Sign-in

CryptPad is set to SSO only by default (`enforced: true`, `cpPassword: false`). On the first
sign-in the server creates a random key seed for the account and keeps it in the `data` volume.
The browser derives the account keys from that seed and the CryptPad password, empty by
default. A password change in the user domain does not change the keys.

`CRYPTPAD_PASSWORD=yes` sets `cpPassword: true` with `forceCpPassword: false`: an SSO account
may add a CryptPad password from its settings. The server then records `password: true` for
the account and asks for it after Dex. This cannot be undone from the module.

`CRYPTPAD_LOCAL_ACCOUNTS=yes` sets `enforced: false`. The password form shows again, and
CryptPad accepts invitation links. Registration stays closed by the decree below.

`DEX_OTP=yes` adds a TOTP authenticator and `sessions` to the Dex configuration, and
`DEX_SESSIONS_ENABLED=true` to its environment: Dex refuses an `mfa` section without it. Dex
keeps the secrets in `user_identity.mfa_secrets` in `dex.db`. The `reset-otp` action clears
that column, because the Dex image has no API client and its gRPC API is off.

The image patches `www/settings/inner.js` to hide the CryptPad 2FA block for SSO accounts when
`cpPassword` is off. The block asks for the CryptPad password, which these accounts do not
have. `application_config.js` hides the "force 2FA" switch of the admin panel, and
`cryptpad-prepare-volumes` appends `ENFORCE_MFA false` when the last such decree is true.

CryptPad keys an SSO account on the `sub` claim of Dex. The claim holds the connector id, which
is fixed to `ldap`. Changing it would orphan every account.

SSO enforcement only hides the password form. The module also writes the
`RESTRICT_REGISTRATION` decree, so the server refuses accounts with a local password.

Dex reads users through ldapproxy. The login attribute is `uid` for OpenLDAP and
`sAMAccountName` for Samba. The name comes from `displayName`, which Dex then requires. Dex
also requires an email: the module builds one from the login and the domain name, because
CryptPad does not use it. The access group becomes an LDAP filter on the members.

## Configuration files

`bin/cryptpad-apply-config` writes every generated file. It runs from `configure-module`, the
`user-domain-changed` event, the access group timer and the module update. It rewrites a file
only when its content changes, and restarts only the container whose files changed.

| File | Content |
| --- | --- |
| `dex/config.yaml` | Issuer, LDAP connector, access group filter. |
| `cryptpad/config.js`, `cryptpad/infra.js` | Origins, paths, admin keys. |
| `cryptpad/sso.js` | SSO plugin settings. Skips the TLS check toward Dex when Let's Encrypt is off. |
| `cryptpad/application_config.js` | Guest options, mounted on `/cryptpad/customize/application_config.js`. |
| `secrets/dex.env`, `secrets/cryptpad.env` | OIDC client secret and LDAP bind password. |

`create-module` generates the OIDC client secret once in `secrets/oidc.env`, mode 0600. It is
never regenerated: Dex and CryptPad must agree on it.

## Let's Encrypt state

`TRAEFIK_LETS_ENCRYPT` is written only after `set_route` succeeds for every route, so it is
`True` only when both certificates exist. `get-configuration` also checks that both Traefik
routes have `lets_encrypt` set on the configured host. The module has `routeadm` on Traefik,
not `certadm`, so it cannot call `get-certificate`.

Restore, clone and move set `TRAEFIK_LETS_ENCRYPT` to `False` first, and call
`configure-module` with `lets_encrypt: false`.

## Backup and restore

`etc/state-include.conf` includes `state/secrets/oidc.env` and the volumes `blob`, `block`,
`data` and `datastore`.

The `org.nethserver.volumes` label lists `blob`, `data` and `datastore`, so the core can place
them on an additional disk at install.

`dex-data` is backed up: its `dex.db` holds the one-time code secrets. Without it, a restore
would let the first person with a user password enrol a new authenticator. It also holds
sessions and signing keys, which only means users sign in again after a restore.

Not backed up: `customize` (rebuilt at each start), `office-dist` and `office-conf`
(downloaded again).

`restore-module/06copyenv` copies the settings from the backup environment.
`restore-module/50configure` and `clone-module/50configure` share `pypkg/cryptpad_copy.py`. It
runs `configure-module` with every setting of the source and `lets_encrypt: false`. A source
that was never configured gives a copy that is not configured.

`configure-module` accepts the saved host names even when another instance uses them, and the
saved user domain even when it is not in the cluster. A new value is still checked.

Without the domain, `cryptpad-apply-config` writes a Dex configuration that matches nobody, so
the services start. The core refuses to bind a missing domain: `cryptpad-domain-changed` binds
it when it comes back, then applies the settings. It runs on `service-ldap-changed` (an internal
domain comes back) and on `user-domain-changed` (an external one).

## Actions

| Action | Role |
| --- | --- |
| `configure-module` | Validate, write the environment, set the routes, bind the user domain, write the files, start the services. |
| `get-configuration` | Read the settings back, with the real Let's Encrypt state. |
| `create-module` | Generate the OIDC client secret. |
| `clone-module`, `restore-module` | Copy the settings, turn Let's Encrypt off, configure. |
| `destroy-module` | Release the user domain binding. |

The Settings page lists the groups of a user domain with the cluster action
`list-domain-groups`.

## Versions

`build-images.sh` pins CryptPad, the SSO plugin, Dex, Node.js and Corepack. Renovate reads
them. CryptPad and the SSO plugin move together, so their updates are not merged
automatically.
