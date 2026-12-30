# Architektur

[English](../architecture.md) · [Français](../fr/architecture.md) · [Español](../es/architecture.md) · [Italiano](../it/architecture.md) · **Deutsch**

Diese Seite ist für Entwickler und für Administratoren, die Fehler im Modul suchen.

## Netzwerk

Das Modul fordert drei TCP-Ports an, die jedes Mal aus `TCP_PORTS` gelesen werden: ein Klon
oder eine Wiederherstellung erhält neue. Traefik veröffentlicht drei Routen:

| Route | Host | Ziel |
| --- | --- | --- |
| `<module_id>` | Haupt-Hostname | Hauptport von CryptPad |
| `<module_id>-sandbox` | Sandbox-Hostname | Sandbox-Port von CryptPad |
| `<module_id>-dex` | Haupt-Hostname, Pfad `/dex` | Dex |

Alle Routen leiten HTTP auf HTTPS um. CryptPad braucht HTTPS auf beiden Origins.

## Komponenten

Ein rootless Pod führt zwei Container aus, dazu den Infra-Container des Pods:

- `cryptpad-app`: das offizielle CryptPad-Image mit dem zusätzlich installierten offiziellen
  [SSO-Plugin](https://github.com/cryptpad/sso), siehe `cryptpad-app/Containerfile`.
- `dex-app`: [Dex](https://dexidp.io), ein OpenID-Connect-Provider, der über ldapproxy mit der
  NS8-Benutzerdomäne verbunden ist.

### Systemd-Units

| Unit | Aufgabe |
| --- | --- |
| `cryptpad.service` | Der Pod. |
| `cryptpad-app.service` | CryptPad. Bereitet vor dem Start die Volumes und das Dekret `RESTRICT_REGISTRATION` vor. |
| `dex-app.service` | Dex. |
| `cryptpad-ldap-group.timer` | Führt alle 15 Minuten `cryptpad-apply-config` aus, um die Zugriffsgruppe zu aktualisieren. |

`configure-module` aktiviert den Pod und beide Container und startet sie namentlich neu.

## Anmeldung

CryptPad ist standardmäßig auf reines SSO eingestellt (`enforced: true`, `cpPassword: false`).
Bei der ersten Anmeldung erzeugt der Server einen zufälligen Schlüssel-Seed für das Konto und
speichert ihn im Volume `data`. Der Browser leitet die Schlüssel des Kontos aus diesem Seed und
dem CryptPad-Kennwort ab, das standardmäßig leer ist. Eine Kennwortänderung in der
Benutzerdomäne ändert die Schlüssel nicht.

`CRYPTPAD_PASSWORD=yes` setzt `cpPassword: true` mit `forceCpPassword: false`: ein SSO-Konto
darf in seinen Einstellungen ein CryptPad-Kennwort hinzufügen. Der Server vermerkt dann
`password: true` für das Konto und fragt nach Dex danach. Dies kann vom Modul aus nicht
rückgängig gemacht werden.

`CRYPTPAD_LOCAL_ACCOUNTS=yes` setzt `enforced: false`. Das Kennwortformular erscheint wieder,
und CryptPad akzeptiert Einladungslinks. Die Registrierung bleibt durch das unten beschriebene
Dekret geschlossen.

`DEX_OTP=yes` ergänzt die Dex-Konfiguration um einen TOTP-Authenticator und `sessions` und die
Umgebung um `DEX_SESSIONS_ENABLED=true`: ohne diese Variable lehnt Dex einen Abschnitt `mfa`
ab. Dex speichert die Geheimnisse in `user_identity.mfa_secrets` in `dex.db`. Die Aktion
`reset-otp` leert diese Spalte, weil das Dex-Image keinen API-Client hat und seine gRPC-API
ausgeschaltet ist.

Das Image patcht `www/settings/inner.js`, um den 2FA-Block von CryptPad für SSO-Konten
auszublenden, wenn `cpPassword` aus ist. Der Block verlangt das CryptPad-Kennwort, das diese
Konten nicht haben. `application_config.js` blendet den Schalter "2FA erzwingen" der
Verwaltungsoberfläche aus, und `cryptpad-prepare-volumes` hängt `ENFORCE_MFA false` an, wenn
das letzte Dekret dieser Art true ist.

CryptPad identifiziert ein SSO-Konto über den Claim `sub` von Dex. Der Claim enthält die ID
des Connectors, die fest auf `ldap` steht. Eine Änderung würde jedes Konto verwaisen lassen.

Die SSO-Erzwingung blendet nur das Kennwortformular aus. Das Modul schreibt zusätzlich das
Dekret `RESTRICT_REGISTRATION`, sodass der Server Konten mit lokalem Kennwort ablehnt.

Dex liest die Benutzer über ldapproxy. Das Anmeldeattribut ist `uid` bei OpenLDAP und
`sAMAccountName` bei Samba. Der Name stammt aus `displayName`, das Dex dann verlangt. Dex
verlangt außerdem eine E-Mail-Adresse: das Modul bildet sie aus dem Anmeldenamen und dem
Domänennamen, weil CryptPad sie nicht verwendet. Die Zugriffsgruppe wird zu einem LDAP-Filter
auf die Mitglieder.

## Konfigurationsdateien

`bin/cryptpad-apply-config` schreibt alle erzeugten Dateien. Es läuft aus `configure-module`,
dem Ereignis `user-domain-changed`, dem Timer der Zugriffsgruppe und dem Modul-Update. Es
schreibt eine Datei nur neu, wenn sich ihr Inhalt ändert, und startet nur den Container neu,
dessen Dateien sich geändert haben.

| Datei | Inhalt |
| --- | --- |
| `dex/config.yaml` | Issuer, LDAP-Connector, Filter der Zugriffsgruppe. |
| `cryptpad/config.js`, `cryptpad/infra.js` | Origins, Pfade, Administratorschlüssel. |
| `cryptpad/sso.js` | Einstellungen des SSO-Plugins. Überspringt die TLS-Prüfung gegenüber Dex, wenn Let's Encrypt aus ist. |
| `cryptpad/application_config.js` | Gastoptionen, eingehängt unter `/cryptpad/customize/application_config.js`. |
| `secrets/dex.env`, `secrets/cryptpad.env` | OIDC-Client-Geheimnis und LDAP-Bind-Kennwort. |

`create-module` erzeugt das OIDC-Client-Geheimnis einmalig in `secrets/oidc.env`, Modus 0600.
Es wird nie neu erzeugt: Dex und CryptPad müssen darin übereinstimmen.

## Zustand von Let's Encrypt

`TRAEFIK_LETS_ENCRYPT` wird erst geschrieben, nachdem `set_route` für jede Route erfolgreich
war, ist also nur dann `True`, wenn beide Zertifikate existieren. `get-configuration` prüft
außerdem, dass beide Traefik-Routen auf dem konfigurierten Host `lets_encrypt` gesetzt haben.
Das Modul hat `routeadm` auf Traefik, nicht `certadm`, und kann daher `get-certificate` nicht
aufrufen.

Wiederherstellung, Klonen und Verschieben setzen zuerst `TRAEFIK_LETS_ENCRYPT` auf `False` und
rufen `configure-module` mit `lets_encrypt: false` auf.

## Backup und Wiederherstellung

`etc/state-include.conf` schließt `state/secrets/oidc.env` und die Volumes `blob`, `block`,
`data` und `datastore` ein.

Das Label `org.nethserver.volumes` führt `blob`, `data` und `datastore` auf, sodass der Core
sie bei der Installation auf eine zusätzliche Festplatte legen kann.

`dex-data` wird gesichert: seine `dex.db` enthält die Geheimnisse der Einmalcodes. Ohne sie
könnte nach einer Wiederherstellung der Erste, der ein Benutzerkennwort hat, einen neuen
Authenticator registrieren. Sie enthält außerdem Sitzungen und Signaturschlüssel, was nur
bedeutet, dass sich die Benutzer nach einer Wiederherstellung erneut anmelden.

Nicht gesichert: `customize` (wird bei jedem Start neu aufgebaut), `office-dist` und
`office-conf` (werden erneut heruntergeladen).

`restore-module/06copyenv` kopiert die Einstellungen aus der Umgebung des Backups.
`restore-module/50configure` und `clone-module/50configure` teilen sich
`pypkg/cryptpad_copy.py`. Es führt `configure-module` mit allen Einstellungen der Quelle und
`lets_encrypt: false` aus. Eine Quelle, die nie konfiguriert wurde, ergibt eine Kopie, die
nicht konfiguriert ist.

`configure-module` akzeptiert die gespeicherten Hostnamen, auch wenn eine andere Instanz sie
verwendet, und die gespeicherte Benutzerdomäne, auch wenn sie nicht im Cluster ist. Ein neuer
Wert wird weiterhin geprüft.

Ohne die Domäne schreibt `cryptpad-apply-config` eine Dex-Konfiguration, die auf niemanden
passt, damit die Dienste starten. Der Core weigert sich, eine fehlende Domäne zu binden:
`cryptpad-domain-changed` bindet sie, wenn sie zurückkommt, und wendet dann die Einstellungen
an. Es läuft bei `service-ldap-changed` (eine interne Domäne kommt zurück) und bei
`user-domain-changed` (eine externe).

## Aktionen

| Aktion | Aufgabe |
| --- | --- |
| `configure-module` | Validieren, die Umgebung schreiben, die Routen setzen, die Benutzerdomäne binden, die Dateien schreiben, die Dienste starten. |
| `get-configuration` | Die Einstellungen zurücklesen, mit dem tatsächlichen Zustand von Let's Encrypt. |
| `create-module` | Das OIDC-Client-Geheimnis erzeugen. |
| `clone-module`, `restore-module` | Die Einstellungen kopieren, Let's Encrypt ausschalten, konfigurieren. |
| `destroy-module` | Die Bindung an die Benutzerdomäne aufheben. |

Die Seite Einstellungen listet die Gruppen einer Benutzerdomäne mit der Cluster-Aktion
`list-domain-groups` auf.

## Versionen

`build-images.sh` legt die Versionen von CryptPad, dem SSO-Plugin, Dex, Node.js und Corepack
fest. Renovate liest sie. CryptPad und das SSO-Plugin werden gemeinsam aktualisiert, daher
werden ihre Updates nicht automatisch gemergt.
