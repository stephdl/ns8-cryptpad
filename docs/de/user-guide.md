# Benutzerhandbuch

[English](../user-guide.md) · [Français](../fr/user-guide.md) · [Español](../es/user-guide.md) · [Italiano](../it/user-guide.md) · **Deutsch**

Dieses Handbuch ist für die Personen, die CryptPad verwenden. Ihr Administrator gibt Ihnen die
Adresse.

CryptPad ist eine Office-Suite im Browser: Dokumente, Tabellen, Präsentationen, Kanban,
Formulare, Umfragen und Whiteboard. Mehrere Personen können dasselbe Dokument gleichzeitig
bearbeiten.

## Anmelden

Öffnen Sie die Adresse, die Ihnen Ihr Administrator gegeben hat, und klicken Sie auf
**Einloggen**. Sie gelangen zur Anmeldeseite Ihres Unternehmens. Verwenden Sie Ihr gewohntes
Firmenkonto und Kennwort.

CryptPad hat kein eigenes Kennwort. Wenn sich Ihr Kennwort ändert, ändert sich in CryptPad
nichts: Ihre Dokumente bleiben, wo sie sind.

Wenn Sie nach dem Kennwort "Login error" erhalten, ist Ihr Konto möglicherweise nicht
zugelassen. Fragen Sie Ihren Administrator.

### Einmalcode

Ihr Administrator kann nach Ihrem Kennwort einen Einmalcode verlangen. Beim ersten Mal zeigt
die Seite einen QR-Code. Scannen Sie ihn mit einer Authenticator-App auf Ihrem Telefon (Aegis,
FreeOTP, Google Authenticator...) und geben Sie den angezeigten 6-stelligen Code ein. Danach
geben Sie bei jeder Anmeldung einen neuen Code ein.

Wenn Sie Ihr Telefon verlieren, bitten Sie Ihren Administrator, Ihren Code zurückzusetzen. Sie
scannen dann einen neuen QR-Code.

### CryptPad-Kennwort

Ihr Administrator kann Ihnen erlauben, ein CryptPad-Kennwort hinzuzufügen. Ohne es speichert
der Server die Schlüssel Ihres Kontos, der Betreiber des Servers könnte Ihre Dokumente also
technisch lesen. Mit ihm können das nur Sie.

Bei Ihrer ersten Anmeldung bietet CryptPad es sofort an: geben Sie es zweimal ein, oder lassen
Sie es leer und fahren Sie fort. Um es später hinzuzufügen, öffnen Sie **Einstellungen**,
**Sicherheit & Datenschutz**, **Dein Passwort ändern**. Lassen Sie "Aktuelles Passwort" leer
und geben Sie das neue Kennwort zweimal ein. Von da an fragt CryptPad nach der Anmeldeseite
Ihres Unternehmens danach.

Bewahren Sie es sicher auf. Niemand kann es zurücksetzen. Wenn Sie es verlieren, verlieren Sie
Ihre Dokumente. Sie können dann auf derselben Seite auch die Zwei-Faktor-Authentifizierung von
CryptPad einschalten. Wenn Ihr Administrator zusätzlich auf der Anmeldeseite einen Einmalcode
verlangt, haben Sie zwei Einträge in Ihrer App und geben zwei Codes ein: einen auf der
Anmeldeseite, einen nach Ihrem CryptPad-Kennwort.

### Zwei-Faktor-Authentifizierung von CryptPad

Geben Sie unter **Einstellungen**, **Sicherheit & Datenschutz** Ihr CryptPad-Kennwort ein und
klicken Sie auf **2FA-Einrichtung starten**. CryptPad zeigt **einmal** einen
Wiederherstellungscode an: bewahren Sie ihn an einem sicheren Ort auf, getrennt von Ihrem
Telefon. Scannen Sie dann den QR-Code und geben Sie zur Bestätigung einen Code ein.

Wenn Sie Ihr Telefon verlieren:

1. Öffnen Sie `/recovery/` unter der CryptPad-Adresse, geben Sie Ihren Benutzernamen und Ihr
   Passwort ein.
2. Fügen Sie Ihren Wiederherstellungscode ein und klicken Sie auf **2FA deaktivieren**. Sie
   sind wieder drin, ohne Zwei-Faktor-Authentifizierung.
3. Ohne den Wiederherstellungscode klicken Sie auf **Wiederherstellungscode vergessen**,
   kopieren Sie den von CryptPad angezeigten Text und senden ihn an Ihren Administrator. Er
   schaltet die Zwei-Faktor-Authentifizierung für Sie aus.

### Eingeladene Konten

Wenn Sie nicht zum Unternehmen gehören, kann Ihnen ein Administrator einen Einladungslink
senden. Öffnen Sie ihn, wählen Sie einen Benutzernamen und ein Kennwort und melden Sie sich
später mit dem Formular auf der Seite **Einloggen** an. Es gelten dieselben Regeln: mit einem
verlorenen Kennwort verlieren Sie Ihre Dokumente.

## Ihr Drive

Nach der Anmeldung enthält **CryptDrive** Ihre Dokumente und Dateien. Erstellen Sie ein
Dokument mit **Neu**. Sortieren Sie Ihre Dokumente in Ordner ein. Jedes Konto hat eine
Speicherplatzbegrenzung, die unten links angezeigt wird.

## Ein Dokument teilen

Klicken Sie in einem Dokument auf **Teilen**. Sie können es teilen mit:

- einem Kontakt oder einem Team in CryptPad, der es dann in seinem Drive findet.
- einem Link. Jeder, der den Link hat, kann das Dokument mit den von Ihnen gewählten Rechten
  öffnen: Ansehen oder Bearbeiten.

Der Link enthält den Schlüssel des Dokuments. Senden Sie ihn nur an die Personen, die es lesen
sollen. Je nach Einstellungen des Servers können Personen ohne Konto ihn möglicherweise nicht
öffnen. Fragen Sie Ihren Administrator.

## Ohne Konto

Möglicherweise können Sie CryptPad ohne Anmeldung öffnen, wenn Ihr Administrator es erlaubt.
Ihre Dokumente werden dann nur in diesem Browser aufbewahrt. Wenn Sie die Browserdaten löschen
oder den Computer wechseln, verlieren Sie sie. Ein Dokument, das kein Konto behält, wird nach
90 Tagen ohne Aktivität gelöscht.

Melden Sie sich an, um Ihre Dokumente dauerhaft zu behalten. Wenn CryptPad fragt "Möchtest du
es jetzt dort speichern?", klicken Sie auf **Speichern**.

## Datenschutz

Die Dokumente werden in Ihrem Browser verschlüsselt, bevor sie den Server erreichen. Der
Server speichert außerdem einen Schlüssel für Ihr Konto, damit Ihre Dokumente bei einem
Zurücksetzen des Kennworts nicht verloren gehen. Das bedeutet, dass der Betreiber des Servers
sie technisch lesen kann. Speichern Sie dort nichts, was Ihr Unternehmen nicht sehen darf.
