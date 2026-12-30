# ns8-cryptpad

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · **Deutsch**

[CryptPad](https://cryptpad.org) für [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad ist eine verschlüsselte kollaborative Office-Suite: Dokumente, Tabellen,
Präsentationen, Kanban, Formulare, Whiteboard. Optionale Euro-Office-Editoren öffnen Word-,
Excel- und PowerPoint-Dateien.

Die Anwender melden sich mit ihrem Konto der NS8-Benutzerdomäne an. Wenn ein Administrator ein
Kennwort in der Benutzerdomäne zurücksetzt, behält der Benutzer alle seine Dokumente. Optionen
ergänzen einen Einmalcode, ein CryptPad-Kennwort oder Konten per Einladung für Personen
außerhalb der Benutzerdomäne: siehe [Kontosicherheit](#kontosicherheit).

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

CryptPad braucht zwei Hostnamen, die auf den Knoten zeigen. Der Haupt-Hostname liefert die
Anwendung und das Schlüsselmaterial. Der Sandbox-Hostname liefert die Editoren in isolierten
Frames.

## Dokumentation

- [Administratorhandbuch](docs/de/admin-guide.md): Installation, Konfiguration, Gäste,
  Kontosicherheit, CryptPad-Administratoren, Backup und Wiederherstellung, Fehlerbehebung.
- [Benutzerhandbuch](docs/de/user-guide.md): für die Personen, die CryptPad verwenden. Anmelden,
  Teilen, was ohne Konto passiert.
- [Architektur](docs/de/architecture.md): Anmeldeablauf, Schlüssel-Seeds, Container, Units,
  Aktionen.

## Schnellstart

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Die Dokumente können auf eine zusätzliche Festplatte des Knotens gelegt werden, die bei der
Installation gewählt wird: siehe das
[Administratorhandbuch](docs/de/admin-guide.md#zusätzliche-festplatte).

Der Befehl gibt den Namen der Instanz aus, zum Beispiel `cryptpad1`. Erstellen Sie zuerst für
beide Hostnamen einen DNS-Eintrag und füllen Sie dann die Seite Einstellungen aus, oder:

```sh
api-cli run module/cryptpad1/configure-module --data '{"host": "cryptpad.example.org", "sandbox_host": "cryptpad-sandbox.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "office": false, "guest_creation": true, "guest_access": true}'
```

Erstellen Sie die DNS-Einträge vor dem ersten Speichern mit Let's Encrypt. Eine
fehlgeschlagene Anfrage wird von öffentlichen Resolvern bis zu 30 Minuten lang als `NXDOMAIN`
zwischengespeichert. Let's Encrypt sperrt außerdem einen Hostnamen nach 5 fehlgeschlagenen
Anfragen für eine Stunde.

Der Server speichert für jedes Konto einen Schlüssel-Seed, sodass die Dokumente bei einem
Zurücksetzen des Kennworts erhalten bleiben. Die Kehrseite: der Betreiber des Servers kann die
Dokumente technisch lesen. Die Daten sind im Ruhezustand verschlüsselt, aber nicht
Ende-zu-Ende gegen den Serverbetreiber verschlüsselt. Informieren Sie Ihre Benutzer, oder
schalten Sie **CryptPad-Kennwort** ein, damit sie eines hinzufügen können.

## Kontosicherheit

Drei Optionen auf der Seite **Sicherheit** des Moduls. Sie sind standardmäßig aus und
funktionieren zusammen. In `configure-module` sind es die optionalen booleschen Werte `otp`,
`cryptpad_password` und `local_accounts`.

| Option | Was sie tut | Wenn Kennwort oder Telefon verloren gehen |
| --- | --- | --- |
| Einmalcode | Dex verlangt nach dem Verzeichniskennwort einen Code aus einer Authenticator-App. Der QR-Code erscheint bei der nächsten Anmeldung. | Setzen Sie den Code auf der Seite **Sicherheit** zurück. Die Dokumente bleiben erhalten. |
| CryptPad-Kennwort | Benutzer der Benutzerdomäne dürfen ein CryptPad-Kennwort hinzufügen: neuen Benutzern wird es bei der ersten Anmeldung angeboten, bestehende Benutzer setzen es in CryptPad unter **Einstellungen**, **Sicherheit & Datenschutz**, wobei "Aktuelles Passwort" leer bleibt. Der Server kann ihre Dokumente dann nicht mehr lesen. | Ein verlorenes CryptPad-Kennwort bedeutet verlorene Dokumente. Niemand kann es zurücksetzen. |
| Eingeladene Konten | Ein CryptPad-Administrator erstellt unter **Administration**, **Benutzerverzeichnis** einmal verwendbare Einladungslinks für Personen außerhalb der Benutzerdomäne. Die offene Registrierung bleibt geschlossen. | Ein verlorenes Kennwort bedeutet verlorene Dokumente. |

Es gibt zwei Arten der Zwei-Faktor-Authentifizierung, mit zwei Codes in der Authenticator-App:

- **Einmalcode von Dex**: wird von der Anmeldeseite für Konten der Benutzerdomäne verlangt. Das
  Zurücksetzen auf der Seite **Sicherheit**, oder
  `api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'`, löscht nur diesen.
- **Zwei-Faktor von CryptPad**: wird von jedem Benutzer in CryptPad unter **Einstellungen**,
  **Sicherheit & Datenschutz** eingeschaltet. Sie verlangt das CryptPad-Kennwort und eignet
  sich daher für eingeladene Konten. Ist **CryptPad-Kennwort** aus, ist sie für Konten der
  Benutzerdomäne ausgeblendet. Ist es an, sehen diese sie, müssen aber zuerst ihr
  CryptPad-Kennwort setzen, sonst lautet die Antwort "Ungültiger Benutzername oder Passwort".

Ein Benutzer der Benutzerdomäne mit einem CryptPad-Kennwort kann beide einschalten: er gibt
dann den Dex-Code auf der Anmeldeseite und den CryptPad-Code nach seinem CryptPad-Kennwort ein.
Der Dex-Code allein genügt normalerweise.

So entfernen Sie die CryptPad-Zwei-Faktor-Authentifizierung eines Benutzers, der seine App
verloren hat:

1. Der Benutzer öffnet `https://<host>/recovery/`, gibt seinen Benutzernamen und sein Passwort
   ein, dann den Wiederherstellungscode, den CryptPad beim Einschalten der
   Zwei-Faktor-Authentifizierung einmal angezeigt hat.
2. Ohne Wiederherstellungscode klickt er auf derselben Seite auf
   **Wiederherstellungscode vergessen** und sendet den angezeigten Text an einen
   CryptPad-Administrator.
3. Der Administrator öffnet **Administration**, **Datenbank**, fügt den Text bei
   **2FA-Wiederherstellung** ein, klickt auf **2FA für diesen Account deaktivieren**, dann
   innerhalb von 3 Sekunden auf **Deaktivieren** und **Bist du sicher?**.

Der CryptPad-Administrationsschalter, der die Zwei-Faktor-Authentifizierung für alle erzwingt,
ist ausgeblendet: er würde die Konten ohne CryptPad-Kennwort aussperren, einschließlich der
Administratoren. Wurde er trotzdem gesetzt, starten Sie das Modul auf der Seite Status neu,
und er wird aufgehoben.

Das Ausschalten von **CryptPad-Kennwort** entfernt die bereits gesetzten Kennwörter nicht. Das
Ausschalten von **Eingeladene Konten** blendet das Formular aus, aber eingeladene Personen
können sich weiterhin über `https://<host>/login/#standard-login` anmelden.

Das E-Mail-Feld der Benutzerdomäne wird nicht benötigt. Dex bildet eine Adresse aus dem
Anzeigenamen und der Domäne. CryptPad verwendet sie nicht.

Weitere Details im [Administratorhandbuch](docs/de/admin-guide.md#kontosicherheit).

## Bekannte Einschränkungen

- Browser brauchen für beide Hostnamen ein vertrauenswürdiges Zertifikat. Mit einem
  selbstsignierten Zertifikat bleibt das Drive in Chrome bei "Drive laden" stehen.
- Dex braucht das Attribut `displayName`. Das eingebaute Konto `Administrator` einer
  Samba-Domäne hat keines und kann sich nicht anmelden. Verwenden Sie ein normales Konto.
- Die Gastoptionen wirken nur im Browser. Ein veränderter Client kann weiterhin Daten auf dem
  Server speichern. Das Gleiche gilt für die ausgeblendeten Zwei-Faktor-Schalter von CryptPad.
- `reset-otp` braucht den exakten Anmeldenamen, mit gleicher Groß- und Kleinschreibung, eines
  Benutzers, der sich einmal angemeldet hat.
- Euro-Office lädt beim ersten Start nach dem Einschalten mehrere hundert MB herunter.

## Tests

Die Robot-Framework-Tests in [tests/](tests/) laufen in der CI auf einem frischen NS8-Knoten.
Sie installieren das Modul, prüfen, dass eine unbekannte Benutzerdomäne abgelehnt wird, lesen
die Konfiguration zurück, prüfen die Optionen der Kontosicherheit und `reset-otp` und
entfernen dann das Modul. Dokumente und Let's Encrypt sind nicht abgedeckt: sie brauchen einen
öffentlichen DNS-Namen. Testen Sie sie von Hand auf einem Knoten.

Führen Sie die Suite auf Ihrem eigenen Knoten aus mit:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```

Die Unit-Tests in [tests/unit/](tests/unit/) prüfen, wer sich anmelden darf, auf OpenLDAP und Active Directory, sowie die Dateien, die das Modul für Dex und CryptPad schreibt. Sie brauchen nur podman und laufen mit Python 3.11 und 3.13, wie der NS8 Core:

```sh
tests/unit/run.sh
```

## Übersetzungen

Die Oberfläche ist ins Englische, Französische, Italienische, Deutsche, Spanische,
Portugiesische, brasilianische Portugiesisch und Baskische übersetzt, in
`ui/public/i18n/<lang>/translation.json`. Diese README und die Seiten in `docs/` sind ins
Französische, Spanische, Italienische und Deutsche übersetzt, in `README.<lang>.md` und
`docs/<lang>/`.
