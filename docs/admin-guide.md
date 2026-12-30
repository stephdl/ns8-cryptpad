# Admin guide

**English** · [Français](fr/admin-guide.md) · [Español](es/admin-guide.md) · [Italiano](it/admin-guide.md) · [Deutsch](de/admin-guide.md)

This guide is for the NS8 administrator who installs and runs CryptPad.

## Install

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

The module needs a user domain on the cluster, OpenLDAP or Samba. Create one first in
**Domains and users**.

### Additional disk

The documents can live on an additional disk of the node. When the node has one, the install
dialog lets you choose a disk for three volumes:

| Volume | Content |
| --- | --- |
| `datastore` | The encrypted documents. It holds most of the data. |
| `blob` | The uploaded files. |
| `data` | The key seeds of the accounts, the pins, the decrees, and the archive of deleted documents. |

Without `data`, nobody can open their documents again. Put it on a disk as reliable as the
others. The other volumes stay on the default disk, they are small.

From the command line, give the mount point of the disk for each volume:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/cryptpad:latest","node":1,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

The choice is made when the instance is created. An instance installed before this option
keeps `data` on the default disk. To move an instance to another disk, move it in the
software center and pick the disk: the core copies the volumes with rsync. From the command
line, a move is a clone that replaces the source:

```sh
api-cli run cluster/clone-module --data '{"module":"cryptpad1","node":1,"replace":true,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

## Before the first configuration

CryptPad needs two host names, both pointing to the node:

- the main host, for example `cryptpad.example.org`. People open this one.
- the sandbox host, for example `cryptpad-sandbox.example.org`. CryptPad loads the editors
  from it in isolated frames. People never type it.

The two names must differ. A subdomain is enough. CryptPad refuses to run without a separate
sandbox: an editor that is broken into must not reach the keys of the main page.

Create both DNS records before you save with Let's Encrypt, and wait until a public resolver
answers:

```sh
dig +short cryptpad-sandbox.example.org @8.8.8.8
```

If you save before the record exists, public resolvers cache the `NXDOMAIN` answer for up to
30 minutes. Let's Encrypt also blocks the name for an hour after 5 failed requests. When that
happens, wait, or pick a new host name that nobody has looked up yet.

## Settings

| Field | Meaning |
| --- | --- |
| Main host name | Where people open CryptPad. Dex is served on `https://<host>/dex`. |
| Sandbox host name | Second host name, must differ from the main one. |
| Let's Encrypt | Request a certificate for both names. The toggle shows on only when both certificates exist. |
| User domain | The NS8 user domain used to sign in. Required. |
| Access group | Optional. Only members of this group can sign in. Empty lets every user of the domain in. |
| Office editors | Download the Euro-Office editors. This accepts the Euro-Office and ONLYOFFICE licenses. |
| Administrator public keys | CryptPad accounts that get the admin panel, one key per line. |
| Guest access | People who are not signed in can open shared documents. See [Guests](#guests). |
| Guests can create documents | People who are not signed in can create documents. |

Browsers need a trusted certificate on both names. CryptPad opens its websocket from a shared
worker, and Chrome does not apply a certificate exception there: with a self-signed
certificate, the drive stays on "Load drive". Without Let's Encrypt, upload a trusted
certificate in **TLS certificates**.

The office editors are downloaded on the next start and kept in the `office-dist` volume.
This takes several hundred MB and a few minutes.

The access group is read again every 15 minutes, and when the user domain changes. If the
group cannot be read, the last known members are kept. If the group does not exist, nobody can
sign in.

Each save restarts CryptPad. People connected at that moment see it reconnect.

## Guests

By default, anyone who can reach the main host can create documents without signing in.
CryptPad stores them on the server, encrypted, and keeps the key in the link and in the
browser. A document that no account keeps is deleted after 90 days without activity.

Two options under **Authentication** limit this:

- **Guests can create documents** off: people who are not signed in cannot create documents
  or keep them in their browser drive. They can still open and edit documents shared with
  them.
- **Guest access** off: every app asks to sign in, even from a shared link. Documents cannot
  be shared with people outside the user domain anymore. This also covers the first option.

CryptPad applies both options in the browser. They hide the features from normal use. A
modified client can still store data on the server. People must reload CryptPad to see the
change.

The CryptPad admin panel does not have these options. The module writes them in
`/cryptpad/customize/application_config.js`.

## Account security

The **Security** page of the module holds these options. Each block has its own **Save**
button, and saving keeps the fields of the Settings page as they are.

Users of the user domain sign in through Dex with their directory password. The email
attribute is not needed: Dex builds an address from the display name and the domain.

By default, the server keeps a key seed for each account. A password reset in the directory
keeps the documents, but the operator of the server can technically read them. The options
below change this.

### One-time code

With **Ask for a one-time code** on, Dex asks for a code from an authenticator app (Aegis, FreeOTP,
Google Authenticator...) after the directory password. At the next sign-in, each user scans a
QR code and enters a first code. The app shows the entry as `CryptPad <host>`.

When a user loses the app, enter their login name in **Reset a one-time code** on the Security page,
or run the command below. This only resets the one-time code of Dex. It does not touch the
CryptPad two-factor authentication of invited accounts:

```sh
api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'
```

The user scans a new QR code at the next sign-in. Turning the option off and on again keeps
the codes already set up.

### CryptPad password

With **CryptPad password** on, each user of the user domain can add a CryptPad password:

- At their first sign-in, CryptPad offers it right after Dex: "Add a CryptPad password for
  extra security or leave empty and continue". Leaving it empty keeps the account as before.
- Users who already have an account, or left it empty, set it later in CryptPad **Settings**,
  **Security & Privacy**, **Change your password**, with "Current password" left empty.

From then on, CryptPad asks for it after Dex, and the server can no longer rebuild the keys of
the account.

- A lost CryptPad password loses the documents. Nobody can reset it, and a directory password
  reset does not help.
- The password is optional and per user. Accounts that do not set one keep working as before.
- Turning the option off does not remove the passwords already set. Those users keep entering
  it, and can no longer change it.
- Users with a CryptPad password can also turn on the CryptPad two-factor authentication.

### Invited accounts

With **Invited accounts** on, the CryptPad sign-in page shows the user name and password form
next to the user domain button. Registration stays closed: only invitation links create
accounts.

1. A CryptPad administrator opens **Administration**, **User directory**.
2. They fill a name and click **Create invitation link**.
3. They send the link through any channel. CryptPad does not send emails.

Each link creates one account. The invited person picks a user name and a password. A lost
password loses the documents. They protect their account with the CryptPad two-factor
authentication in **Settings**, **Security & Privacy**.

Turning the option off hides the form. Invited accounts keep their data and can still sign in
from `https://<host>/login/#standard-login`.

### CryptPad two-factor authentication

CryptPad has its own two-factor authentication, which asks for the CryptPad password. While
**CryptPad password** is off, accounts of the user domain have none, so the block is hidden for
them. While it is on, CryptPad shows the block to every account: users of the user domain must
set their CryptPad password before they turn on two-factor, or it answers "Invalid username or
password".

A user of the user domain with a CryptPad password can turn on both the one-time code of Dex
and the CryptPad two-factor. They then enter two codes: the Dex one at the sign-in page, the
CryptPad one after their CryptPad password. Their app shows two entries.

When a user loses their app, CryptPad turns two-factor off in two ways, tested on CryptPad
2026.10:

1. With the recovery code CryptPad showed once at setup: the user opens
   `https://<host>/recovery/`, enters their user name and password, pastes the recovery code
   and clicks **Disable 2FA**. They land on their drive.
2. Without it: on the same page, the user clicks **Forgot recovery code**. CryptPad shows a
   signed text that starts with `"intent": "Disable TOTP"`. The user sends it to a CryptPad
   administrator, who opens **Administration**, **Database**, pastes it in **2FA Recovery** and
   clicks **Disable 2FA for this account**. The report must say "Signature verification
   success: true". Then click **Disable**, and **Are you sure?** within 3 seconds, or the
   button comes back and nothing happens. CryptPad shows **Success**.

`reset-otp` does not touch any of this: it only clears the one-time code of Dex.

The CryptPad admin panel can force it on every account. That would lock out the accounts of
the user domain without a CryptPad password, administrators included. The module hides this
switch. If it was set anyway, the module cancels it at the next start of CryptPad: restart
the module from the Status page.

## CryptPad administrators

The CryptPad admin panel sets the storage limit, closes the crowdfunding button, reads the
instance statistics and handles support tickets. It is reached from the account menu.

A user gets it when their public signing key is in the module Settings:

1. The user signs in once. The key exists only after the first sign-in.
2. The user opens **Settings** in CryptPad and copies the public signing key.
3. You paste it in **Administrator public keys** in the module Settings, one key per line.

The full `[user@host/key=]` form and the bare 44 character key are both accepted.

The storage limit is 50 MB per account by default. Change it in the CryptPad admin panel, for
everyone or for one account. CryptPad keeps it in its own data, which is in the backup.

## Backup, restore, clone and move

The module backup holds the documents, the files, the accounts and their key seeds, and the
OIDC secret. Without the `data` volume, nobody can open their documents again.

### Restore

Let's Encrypt is turned off on restore: the DNS may not point to the new node yet. Turn it on
again in Settings once both names resolve to the node.

A restore next to a running source gives two instances with the same host names, see below.

### Clone and move

A clone or a move is an identical copy: same host names, same settings, same documents, and it
starts. Only Let's Encrypt is turned off. Turn it on again in Settings once both names resolve
to the node.

While a clone and its source run on the same node with the same host names, Traefik has two
routes for each name. Give one of them new host names in Settings, or remove it.

### User domain not in the cluster

A copy keeps a user domain that is not in the cluster, and starts. Nobody can sign in until the
domain comes back. The module then binds it again and sign-in works, with nothing to save.

## Uninstall

```sh
remove-module --no-preserve cryptpad1
```

This deletes the documents. Take a backup first if you may need them.

## Troubleshooting

**The editor frame shows "this page may be temporarily unavailable".** The sandbox host has no
trusted certificate. Check that Let's Encrypt shows on in Settings. If it shows off, the
request failed for one of the names: look at the task error, fix the DNS, and save once.

**Dex shows "Internal Server Error" after the password.** Read the Dex log:

```sh
runagent -m cryptpad1 podman logs --since 15m dex-app
```

`missing following required attribute(s): ["displayName"]` means the account has no display
name. Set one in the user domain, or use another account. `Invalid credentials` is a wrong
password.

**Nobody can sign in.** Check the access group in Settings. A group that does not exist lets
nobody in. A removed user domain also blocks every sign-in: bring
it back, or pick a new one in Settings.

**Let's Encrypt fails with `NXDOMAIN` although the record exists.** Public resolvers still
cache the old answer. Wait 30 minutes after the last failed save, then save once.

**A user gets "Invalid username or password" when turning on two-factor authentication in
CryptPad.** That block asks for the CryptPad password. Accounts of the user domain have none
unless **CryptPad password** is on and they set one. Use the one-time code instead, or let
them set a CryptPad password first. The block is hidden for them while **CryptPad password**
is off, and shown while it is on.

**A user lost their authenticator app.** For the one-time code of the user domain, use
**Reset a one-time code** on the Security page. For the CryptPad two-factor authentication, see
[CryptPad two-factor authentication](#cryptpad-two-factor-authentication): the user goes to
`/recovery/`, with their recovery code or with the text an administrator pastes in
**Administration**, **Database**, **2FA Recovery**.

**The Disable button of 2FA Recovery does nothing.** It asks **Are you sure?** for 3 seconds
only. Click it again within that time.

**Everyone is asked to set up two-factor authentication and nobody can go further.** Two-factor
was forced for every account from the CryptPad admin panel. Restart the module from the Status
page: the module cancels it at start.

**`reset-otp` answers "This user never signed in to CryptPad".** Dex knows the user only after
a first sign-in, and the name must be the login name (`uid` or `sAMAccountName`), with the
same case. There is nothing to reset.

**A user forgot their CryptPad password, or an invited person forgot theirs.** Nobody can
recover the documents. Documents they shared with others stay available to those people, who
can share them again with a new account.
