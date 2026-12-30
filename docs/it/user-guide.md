# Guida utente

[English](../user-guide.md) · [Français](../fr/user-guide.md) · [Español](../es/user-guide.md) · **Italiano** · [Deutsch](../de/user-guide.md)

Questa guida è per chi usa CryptPad. L'amministratore fornisce l'indirizzo.

CryptPad è una suite per ufficio nel browser: documenti, fogli di calcolo, presentazioni,
kanban, moduli, sondaggi e lavagna. Più persone possono modificare lo stesso documento
contemporaneamente.

## Accedere

Aprire l'indirizzo fornito dall'amministratore e fare clic su **Accedi**. Si arriva alla pagina
di accesso della propria azienda. Usare il proprio account e la propria password aziendali.

CryptPad non ha una password propria. Quando la password cambia, in CryptPad non cambia nulla: i
documenti restano dove sono.

Se dopo la password compare "Login error" (errore di accesso), l'account potrebbe non essere
autorizzato. Chiedere all'amministratore.

### Codice monouso

L'amministratore può richiedere un codice monouso dopo la password. La prima volta, la pagina
mostra un codice QR. Scansionarlo con un'app di autenticazione sul telefono (Aegis, FreeOTP,
Google Authenticator...) e inserire il codice di 6 cifre che mostra. Inserire poi un nuovo
codice a ogni accesso.

Se si perde il telefono, chiedere all'amministratore di reimpostare il codice. Si dovrà
scansionare un nuovo codice QR.

### Password CryptPad

L'amministratore può consentire di aggiungere una password CryptPad. Senza, il server conserva
le chiavi dell'account, quindi chi gestisce il server potrebbe tecnicamente leggere i
documenti. Con la password, può farlo solo l'utente.

Al primo accesso, CryptPad la propone subito: digitarla due volte, oppure lasciare vuoto e
continuare. Per aggiungerla in seguito, aprire **Impostazioni**, **Sicurezza e privacy**,
**Modifica la tua password**. Lasciare vuota "Password attuale" e digitare due volte la nuova
password. Da quel momento, CryptPad la chiede dopo la pagina di accesso dell'azienda.

Conservarla con cura. Nessuno può reimpostarla. Se la si perde, si perdono i documenti. Nella
stessa pagina si può allora attivare anche l'autenticazione a due fattori di CryptPad. Se
l'amministratore richiede anche un codice monouso nella pagina di accesso, si hanno due voci
nell'app e si inseriscono due codici: uno nella pagina di accesso, uno dopo la password
CryptPad.

### Autenticazione a due fattori di CryptPad

In **Impostazioni**, **Sicurezza e privacy**, inserire la password CryptPad e fare clic su
**Inizia la configurazione dell'autenticazione a due fattori**. CryptPad mostra un codice di
recupero **una sola volta**: salvarlo in un posto sicuro, lontano dal telefono. Scansionare poi
il codice QR e inserire un codice per confermare.

Se si perde il telefono:

1. Aprire `/recovery/` sull'indirizzo di CryptPad, inserire nome utente e password.
2. Incollare il codice di recupero e fare clic su
   **Disabilita l'autenticazione a due fattori**. Si rientra, senza l'autenticazione a due
   fattori.
3. Senza il codice di recupero, fare clic su **Ho dimenticato il codice di recupero**, copiare
   il testo mostrato da CryptPad e inviarlo all'amministratore. Sarà lui a disattivare
   l'autenticazione a due fattori.

### Account invitati

Chi non fa parte dell'azienda può ricevere da un amministratore un link di invito. Aprirlo,
scegliere un nome utente e una password, e accedere in seguito con il form nella pagina
**Accedi**. Valgono le stesse regole: una password persa fa perdere i documenti.

## Il proprio drive

Dopo l'accesso, **CryptDrive** contiene documenti e file. Creare un documento con **Nuovo**.
Organizzare i documenti in cartelle. Ogni account ha un limite di spazio, indicato in basso a
sinistra.

## Condividere un documento

Fare clic su **Condividi** in un documento. Si può condividere con:

- un contatto o un team in CryptPad, che lo trova poi nel proprio drive.
- un link. Chiunque abbia il link può aprire il documento, con i diritti scelti: visualizzare o
  modificare.

Il link contiene la chiave del documento. Inviarlo solo alle persone che devono leggerlo. A
seconda delle impostazioni del server, le persone senza account potrebbero non riuscire ad
aprirlo. Chiedere all'amministratore.

## Senza un account

Se l'amministratore lo consente, potrebbe essere possibile aprire CryptPad senza accedere. I
documenti vengono allora conservati solo in questo browser. Se si cancellano i dati del browser
o si cambia computer, vanno persi. Un documento che nessun account conserva viene eliminato
dopo 90 giorni di inattività.

Accedere per conservare i documenti in modo permanente. Quando CryptPad chiede se salvare il
documento nel CryptDrive, fare clic su **Salva**.

## Riservatezza

I documenti vengono cifrati nel browser prima di raggiungere il server. Il server conserva
anche una chiave dell'account, così il reset di una password non fa perdere i documenti. Ciò
significa che chi gestisce il server può tecnicamente leggerli. Non salvarvi nulla che
l'azienda non debba vedere.
