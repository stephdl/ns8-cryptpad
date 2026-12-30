# Administratorhandbuch

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · [Español](../es/admin-guide.md) · [Italiano](../it/admin-guide.md) · **Deutsch**

Dieses Handbuch ist für den NS8-Administrator, der CryptPad installiert und betreibt.

## Installation

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Das Modul braucht eine Benutzerdomäne auf dem Cluster, OpenLDAP oder Samba. Erstellen Sie
zuerst eine unter **Domänen und Benutzer**.

### Zusätzliche Festplatte

Die Dokumente können auf einer zusätzlichen Festplatte des Knotens liegen. Wenn der Knoten
eine hat, lässt Sie der Installationsdialog für drei Volumes eine Festplatte wählen:

| Volume | Inhalt |
| --- | --- |
| `datastore` | Die verschlüsselten Dokumente. Hier liegen die meisten Daten. |
| `blob` | Die hochgeladenen Dateien. |
| `data` | Die Schlüssel-Seeds der Konten, die Pins, die Dekrete und das Archiv der gelöschten Dokumente. |

Ohne `data` kann niemand seine Dokumente je wieder öffnen. Legen Sie es auf eine Festplatte,
die so zuverlässig wie die anderen ist. Die anderen Volumes bleiben auf der
Standardfestplatte, sie sind klein.

Geben Sie über die Befehlszeile für jedes Volume den Einhängepunkt der Festplatte an:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/cryptpad:latest","node":1,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

Die Wahl wird beim Erstellen der Instanz getroffen. Eine Instanz, die vor dieser Option
installiert wurde, behält `data` auf der Standardfestplatte. Um eine Instanz auf eine andere
Festplatte zu verschieben, verschieben Sie sie im SoftwareCenter und wählen Sie die
Festplatte: der Core kopiert die Volumes mit rsync. Über die Befehlszeile ist ein Verschieben
ein Klon, der die Quelle ersetzt:

```sh
api-cli run cluster/clone-module --data '{"module":"cryptpad1","node":1,"replace":true,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

## Vor der ersten Konfiguration

CryptPad braucht zwei Hostnamen, die beide auf den Knoten zeigen:

- den Haupt-Hostnamen, zum Beispiel `cryptpad.example.org`. Diesen öffnen die Anwender.
- den Sandbox-Hostnamen, zum Beispiel `cryptpad-sandbox.example.org`. CryptPad lädt die
  Editoren von dort in isolierten Frames. Die Anwender geben ihn nie ein.

Die beiden Namen müssen sich unterscheiden. Eine Subdomain genügt. CryptPad läuft nicht ohne
eine getrennte Sandbox: ein Editor, in den eingebrochen wird, darf nicht an die Schlüssel der
Hauptseite gelangen.

Erstellen Sie beide DNS-Einträge, bevor Sie mit Let's Encrypt speichern, und warten Sie, bis
ein öffentlicher Resolver antwortet:

```sh
dig +short cryptpad-sandbox.example.org @8.8.8.8
```

Wenn Sie speichern, bevor der Eintrag existiert, speichern öffentliche Resolver die Antwort
`NXDOMAIN` bis zu 30 Minuten lang zwischen. Let's Encrypt sperrt den Namen außerdem nach 5
fehlgeschlagenen Anfragen für eine Stunde. Wenn das passiert, warten Sie, oder wählen Sie
einen neuen Hostnamen, den noch niemand abgefragt hat.

## Einstellungen

| Feld | Bedeutung |
| --- | --- |
| Haupt-Hostname | Wo die Anwender CryptPad öffnen. Dex wird unter `https://<host>/dex` bereitgestellt. |
| Sandbox-Hostname | Zweiter Hostname, muss sich vom Haupt-Hostnamen unterscheiden. |
| Let's Encrypt | Ein Zertifikat für beide Namen anfordern. Der Schalter wird nur dann als eingeschaltet angezeigt, wenn beide Zertifikate existieren. |
| Benutzerdomäne | Die NS8-Benutzerdomäne für die Anmeldung. Erforderlich. |
| Zugriffsgruppe | Optional. Nur Mitglieder dieser Gruppe können sich anmelden. Leer lässt jeden Benutzer der Domäne zu. |
| Office-Editoren | Die Euro-Office-Editoren herunterladen. Damit akzeptieren Sie die Lizenzen von Euro-Office und ONLYOFFICE. |
| Öffentliche Schlüssel der Administratoren | CryptPad-Konten, die die Verwaltungsoberfläche erhalten, ein Schlüssel pro Zeile. |
| Gastzugang | Nicht angemeldete Personen können geteilte Dokumente öffnen. Siehe [Gäste](#gäste). |
| Gäste können Dokumente erstellen | Nicht angemeldete Personen können Dokumente erstellen. |

Browser brauchen für beide Namen ein vertrauenswürdiges Zertifikat. CryptPad öffnet seinen
Websocket aus einem Shared Worker, und Chrome wendet dort keine Zertifikatsausnahme an: mit
einem selbstsignierten Zertifikat bleibt das Drive bei "Drive laden" stehen. Laden Sie ohne
Let's Encrypt ein vertrauenswürdiges Zertifikat unter **TLS-Zertifikate** hoch.

Die Office-Editoren werden beim nächsten Start heruntergeladen und im Volume `office-dist`
aufbewahrt. Das dauert einige Minuten und belegt mehrere hundert MB.

Die Zugriffsgruppe wird alle 15 Minuten und bei Änderungen an der Benutzerdomäne neu gelesen.
Kann die Gruppe nicht gelesen werden, bleiben die zuletzt bekannten Mitglieder erhalten.
Existiert die Gruppe nicht, kann sich niemand anmelden.

Jedes Speichern startet CryptPad neu. Wer in diesem Moment verbunden ist, sieht, wie die
Verbindung wiederhergestellt wird.

## Gäste

Standardmäßig kann jeder, der den Haupt-Hostnamen erreicht, ohne Anmeldung Dokumente
erstellen. CryptPad speichert sie verschlüsselt auf dem Server und bewahrt den Schlüssel im
Link und im Browser auf. Ein Dokument, das kein Konto behält, wird nach 90 Tagen ohne
Aktivität gelöscht.

Zwei Optionen unter **Authentifizierung** schränken dies ein:

- **Gäste können Dokumente erstellen** aus: nicht angemeldete Personen können keine Dokumente
  erstellen oder in ihrem Browser-Drive behalten. Sie können weiterhin Dokumente öffnen und
  bearbeiten, die mit ihnen geteilt wurden.
- **Gastzugang** aus: jede Anwendung verlangt die Anmeldung, auch über einen geteilten Link.
  Dokumente können nicht mehr mit Personen außerhalb der Benutzerdomäne geteilt werden. Dies
  schließt auch die erste Option ein.

CryptPad wendet beide Optionen im Browser an. Sie blenden die Funktionen für die normale
Nutzung aus. Ein veränderter Client kann weiterhin Daten auf dem Server speichern. Die
Anwender müssen CryptPad neu laden, um die Änderung zu sehen.

Die CryptPad-Verwaltungsoberfläche hat diese Optionen nicht. Das Modul schreibt sie in
`/cryptpad/customize/application_config.js`.

## Kontosicherheit

Die Seite **Sicherheit** des Moduls enthält diese Optionen. Jeder Block hat eine eigene
Schaltfläche **Speichern**, und das Speichern lässt die Felder der Seite Einstellungen
unverändert.

Benutzer der Benutzerdomäne melden sich über Dex mit ihrem Verzeichniskennwort an. Das
E-Mail-Attribut wird nicht benötigt: Dex bildet eine Adresse aus dem Anzeigenamen und der
Domäne.

Standardmäßig speichert der Server für jedes Konto einen Schlüssel-Seed. Ein Zurücksetzen des
Kennworts im Verzeichnis behält die Dokumente, aber der Betreiber des Servers kann sie
technisch lesen. Die folgenden Optionen ändern das.

### Einmalcode

Ist **Einmalcode verlangen** eingeschaltet, verlangt Dex nach dem Verzeichniskennwort einen
Code aus einer Authenticator-App (Aegis, FreeOTP, Google Authenticator...). Bei der nächsten
Anmeldung scannt jeder Benutzer einen QR-Code und gibt einen ersten Code ein. Die App zeigt den
Eintrag als `CryptPad <host>` an.

Wenn ein Benutzer die App verliert, geben Sie auf der Seite Sicherheit seinen Anmeldenamen bei
**Einmalcode zurücksetzen** ein, oder führen Sie den folgenden Befehl aus. Dies setzt nur den
Einmalcode von Dex zurück. Die Zwei-Faktor-Authentifizierung von CryptPad der eingeladenen
Konten bleibt unberührt:

```sh
api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'
```

Der Benutzer scannt bei der nächsten Anmeldung einen neuen QR-Code. Das Aus- und erneute
Einschalten der Option behält die bereits eingerichteten Codes.

### CryptPad-Kennwort

Ist **CryptPad-Kennwort** eingeschaltet, kann jeder Benutzer der Benutzerdomäne ein
CryptPad-Kennwort hinzufügen:

- Bei der ersten Anmeldung bietet CryptPad es direkt nach Dex an: "Füge ein CryptPad-Passwort
  für zusätzliche Sicherheit hinzu oder lasse es leer und fahre fort". Bleibt es leer, bleibt
  das Konto wie bisher.
- Benutzer, die bereits ein Konto haben oder das Feld leer gelassen haben, setzen es später in
  CryptPad unter **Einstellungen**, **Sicherheit & Datenschutz**, **Dein Passwort ändern**,
  wobei "Aktuelles Passwort" leer bleibt.

Von da an fragt CryptPad nach Dex danach, und der Server kann die Schlüssel des Kontos nicht
mehr wiederherstellen.

- Ein verlorenes CryptPad-Kennwort bedeutet verlorene Dokumente. Niemand kann es zurücksetzen,
  und ein Zurücksetzen des Verzeichniskennworts hilft nicht.
- Das Kennwort ist optional und gilt pro Benutzer. Konten, die keines setzen, funktionieren
  wie bisher.
- Das Ausschalten der Option entfernt die bereits gesetzten Kennwörter nicht. Diese Benutzer
  geben es weiterhin ein und können es nicht mehr ändern.
- Benutzer mit einem CryptPad-Kennwort können auch die Zwei-Faktor-Authentifizierung von
  CryptPad einschalten.

### Eingeladene Konten

Ist **Eingeladene Konten** eingeschaltet, zeigt die CryptPad-Anmeldeseite neben der
Schaltfläche der Benutzerdomäne das Formular für Benutzername und Kennwort. Die
Registrierung bleibt geschlossen: nur Einladungslinks erstellen Konten.

1. Ein CryptPad-Administrator öffnet **Administration**, **Benutzerverzeichnis**.
2. Er trägt einen Namen ein und klickt auf **Einladungslink erstellen**.
3. Er sendet den Link über einen beliebigen Kanal. CryptPad versendet keine E-Mails.

Jeder Link erstellt ein Konto. Die eingeladene Person wählt einen Benutzernamen und ein
Kennwort. Ein verlorenes Kennwort bedeutet verlorene Dokumente. Sie schützt ihr Konto mit der
Zwei-Faktor-Authentifizierung von CryptPad unter **Einstellungen**,
**Sicherheit & Datenschutz**.

Das Ausschalten der Option blendet das Formular aus. Eingeladene Konten behalten ihre Daten
und können sich weiterhin über `https://<host>/login/#standard-login` anmelden.

### Zwei-Faktor-Authentifizierung von CryptPad

CryptPad hat eine eigene Zwei-Faktor-Authentifizierung, die das CryptPad-Kennwort verlangt.
Solange **CryptPad-Kennwort** aus ist, haben Konten der Benutzerdomäne keines, daher ist der
Block für sie ausgeblendet. Solange die Option an ist, zeigt CryptPad den Block jedem Konto:
Benutzer der Benutzerdomäne müssen ihr CryptPad-Kennwort setzen, bevor sie die
Zwei-Faktor-Authentifizierung einschalten, sonst lautet die Antwort "Ungültiger Benutzername
oder Passwort".

Ein Benutzer der Benutzerdomäne mit einem CryptPad-Kennwort kann sowohl den Einmalcode von
Dex als auch die Zwei-Faktor-Authentifizierung von CryptPad einschalten. Er gibt dann zwei
Codes ein: den von Dex auf der Anmeldeseite, den von CryptPad nach seinem CryptPad-Kennwort.
Seine App zeigt zwei Einträge.

Wenn ein Benutzer seine App verliert, schaltet CryptPad die Zwei-Faktor-Authentifizierung auf
zwei Wegen aus, getestet mit CryptPad 2026.10:

1. Mit dem Wiederherstellungscode, den CryptPad bei der Einrichtung einmal angezeigt hat: der
   Benutzer öffnet `https://<host>/recovery/`, gibt seinen Benutzernamen und sein Passwort
   ein, fügt den Wiederherstellungscode ein und klickt auf **2FA deaktivieren**. Er gelangt in
   sein Drive.
2. Ohne ihn: auf derselben Seite klickt der Benutzer auf
   **Wiederherstellungscode vergessen**. CryptPad zeigt einen signierten Text an, der mit
   `"intent": "Disable TOTP"` beginnt. Der Benutzer sendet ihn an einen
   CryptPad-Administrator. Dieser öffnet **Administration**, **Datenbank**, fügt ihn bei
   **2FA-Wiederherstellung** ein und klickt auf **2FA für diesen Account deaktivieren**. Der
   Bericht muss "Signaturprüfung erfolgreich: wahr" angeben. Klicken Sie dann auf
   **Deaktivieren** und innerhalb von 3 Sekunden auf **Bist du sicher?**, sonst erscheint die
   Schaltfläche wieder und nichts passiert. CryptPad zeigt **Erfolg** an.

`reset-otp` berührt nichts davon: es löscht nur den Einmalcode von Dex.

Die CryptPad-Verwaltungsoberfläche kann die Zwei-Faktor-Authentifizierung für jedes Konto
erzwingen. Das würde die Konten
der Benutzerdomäne ohne CryptPad-Kennwort aussperren, einschließlich der Administratoren. Das
Modul blendet diesen Schalter aus. Wurde er trotzdem gesetzt, hebt das Modul ihn beim
nächsten Start von CryptPad auf: starten Sie das Modul auf der Seite Status neu.

## CryptPad-Administratoren

Die CryptPad-Verwaltungsoberfläche legt die Speicherplatzbegrenzung fest, deaktiviert die
Crowdfunding-Schaltfläche, liest die Statistiken der Instanz und bearbeitet
Support-Tickets. Sie ist über das Kontomenü erreichbar.

Ein Benutzer erhält sie, wenn sein öffentlicher Signaturschlüssel in den Einstellungen des
Moduls eingetragen ist:

1. Der Benutzer meldet sich einmal an. Der Schlüssel existiert erst nach der ersten Anmeldung.
2. Der Benutzer öffnet **Einstellungen** in CryptPad und kopiert den öffentlichen
   Signaturschlüssel.
3. Sie fügen ihn in den Einstellungen des Moduls bei **Öffentliche Schlüssel der
   Administratoren** ein, ein Schlüssel pro Zeile.

Sowohl die vollständige Form `[user@host/key=]` als auch der nackte Schlüssel mit 44 Zeichen
werden akzeptiert.

Die Speicherplatzbegrenzung beträgt standardmäßig 50 MB pro Konto. Ändern Sie sie in der
CryptPad-Verwaltungsoberfläche, für alle oder für ein einzelnes Konto. CryptPad speichert sie
in seinen eigenen Daten, die im Backup enthalten sind.

## Backup, Wiederherstellung, Klonen und Verschieben

Das Backup des Moduls enthält die Dokumente, die Dateien, die Konten und deren
Schlüssel-Seeds sowie das OIDC-Geheimnis. Ohne das Volume `data` kann niemand seine Dokumente
je wieder öffnen.

### Wiederherstellung

Let's Encrypt wird bei der Wiederherstellung ausgeschaltet: der DNS zeigt möglicherweise noch
nicht auf den neuen Knoten. Schalten Sie es in den Einstellungen wieder ein, sobald beide
Namen auf den Knoten aufgelöst werden.

Eine Wiederherstellung neben einer laufenden Quelle ergibt zwei Instanzen mit denselben
Hostnamen, siehe unten.

### Klonen und Verschieben

Ein Klon oder ein Verschieben ist eine identische Kopie: gleiche Hostnamen, gleiche
Einstellungen, gleiche Dokumente, und sie startet. Nur Let's Encrypt ist ausgeschaltet.
Schalten Sie es in den Einstellungen wieder ein, sobald beide Namen auf den Knoten aufgelöst
werden.

Solange ein Klon und seine Quelle mit denselben Hostnamen auf demselben Knoten laufen, hat
Traefik zwei Routen für jeden Namen. Geben Sie einem von beiden in den Einstellungen neue
Hostnamen, oder entfernen Sie ihn.

### Benutzerdomäne nicht im Cluster

Eine Kopie behält eine Benutzerdomäne, die nicht im Cluster ist, und startet. Niemand kann
sich anmelden, bis die Domäne zurückkommt. Dann bindet das Modul sie erneut, und die
Anmeldung funktioniert, ohne dass etwas gespeichert werden muss.

## Deinstallation

```sh
remove-module --no-preserve cryptpad1
```

Damit werden die Dokumente gelöscht. Erstellen Sie vorher ein Backup, falls Sie sie noch
brauchen könnten.

## Fehlerbehebung

**Der Editor-Frame zeigt "this page may be temporarily unavailable".** Der Sandbox-Hostname
hat kein vertrauenswürdiges Zertifikat. Prüfen Sie, ob Let's Encrypt in den Einstellungen
als eingeschaltet angezeigt wird. Wird es als ausgeschaltet angezeigt, ist die Anfrage für einen der Namen
fehlgeschlagen: sehen Sie sich den Fehler der Aufgabe an, korrigieren Sie den DNS und
speichern Sie einmal.

**Dex zeigt nach dem Kennwort "Internal Server Error".** Lesen Sie das Dex-Log:

```sh
runagent -m cryptpad1 podman logs --since 15m dex-app
```

`missing following required attribute(s): ["displayName"]` bedeutet, dass das Konto keinen
Anzeigenamen hat. Setzen Sie einen in der Benutzerdomäne, oder verwenden Sie ein anderes
Konto. `Invalid credentials` bedeutet ein falsches Kennwort.

**Niemand kann sich anmelden.** Prüfen Sie die Zugriffsgruppe in den Einstellungen. Eine
Gruppe, die nicht existiert, lässt niemanden herein. Eine entfernte Benutzerdomäne blockiert
ebenfalls jede Anmeldung: stellen Sie sie wieder her, oder wählen Sie in den Einstellungen
eine neue.

**Let's Encrypt schlägt mit `NXDOMAIN` fehl, obwohl der Eintrag existiert.** Öffentliche
Resolver haben noch die alte Antwort zwischengespeichert. Warten Sie 30 Minuten nach dem
letzten fehlgeschlagenen Speichern und speichern Sie dann einmal.

**Ein Benutzer erhält "Ungültiger Benutzername oder Passwort", wenn er die
Zwei-Faktor-Authentifizierung in CryptPad einschaltet.** Dieser Block verlangt das
CryptPad-Kennwort. Konten der Benutzerdomäne haben keines, sofern nicht **CryptPad-Kennwort**
eingeschaltet ist und sie eines setzen. Verwenden Sie stattdessen den Einmalcode, oder lassen
Sie sie zuerst ein CryptPad-Kennwort setzen. Der Block ist für sie ausgeblendet, solange
**CryptPad-Kennwort** aus ist, und wird angezeigt, solange es an ist.

**Ein Benutzer hat seine Authenticator-App verloren.** Verwenden Sie für den Einmalcode der
Benutzerdomäne **Einmalcode zurücksetzen** auf der Seite Sicherheit. Für die
Zwei-Faktor-Authentifizierung von CryptPad siehe
[Zwei-Faktor-Authentifizierung von CryptPad](#zwei-faktor-authentifizierung-von-cryptpad): der
Benutzer öffnet `/recovery/`, mit seinem Wiederherstellungscode oder mit dem Text, den ein
Administrator unter **Administration**, **Datenbank**, **2FA-Wiederherstellung** einfügt.

**Die Schaltfläche Deaktivieren der 2FA-Wiederherstellung tut nichts.** Sie fragt nur 3
Sekunden lang **Bist du sicher?**. Klicken Sie innerhalb dieser Zeit erneut.

**Alle werden aufgefordert, die Zwei-Faktor-Authentifizierung einzurichten, und niemand kommt
weiter.** Die Zwei-Faktor-Authentifizierung wurde in der CryptPad-Verwaltungsoberfläche für
jedes Konto erzwungen. Starten Sie das Modul auf der Seite Status neu: das Modul hebt dies
beim Start auf.

**`reset-otp` antwortet "This user never signed in to CryptPad".** Dex kennt den Benutzer erst
nach einer ersten Anmeldung, und der Name muss der Anmeldename sein (`uid` oder
`sAMAccountName`), mit gleicher Groß- und Kleinschreibung. Es gibt nichts zurückzusetzen.

**Ein Benutzer hat sein CryptPad-Kennwort vergessen, oder eine eingeladene Person ihres.**
Niemand kann die Dokumente wiederherstellen. Dokumente, die sie mit anderen geteilt haben,
bleiben für diese Personen verfügbar, die sie mit einem neuen Konto erneut teilen können.
