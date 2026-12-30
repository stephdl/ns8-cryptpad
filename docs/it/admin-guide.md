# Guida per l'amministratore

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · [Español](../es/admin-guide.md) · **Italiano** · [Deutsch](../de/admin-guide.md)

Questa guida è per l'amministratore NS8 che installa e gestisce CryptPad.

## Installazione

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Il modulo richiede un dominio utenti sul cluster, OpenLDAP o Samba. Crearne prima uno in
**Domini e utenti**.

### Disco aggiuntivo

I documenti possono risiedere su un disco aggiuntivo del nodo. Quando il nodo ne ha uno, la
finestra di installazione consente di scegliere un disco per tre volumi:

| Volume | Contenuto |
| --- | --- |
| `datastore` | I documenti cifrati. Contiene la maggior parte dei dati. |
| `blob` | I file caricati. |
| `data` | I seed delle chiavi degli account, i pin, i decreti e l'archivio dei documenti eliminati. |

Senza `data`, nessuno può più aprire i propri documenti. Collocarlo su un disco affidabile
quanto gli altri. Gli altri volumi restano sul disco predefinito: sono piccoli.

Da riga di comando, indicare il punto di montaggio del disco per ogni volume:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/cryptpad:latest","node":1,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

La scelta si fa quando l'istanza viene creata. Un'istanza installata prima di questa opzione
mantiene `data` sul disco predefinito. Per spostare un'istanza su un altro disco, spostarla nel
Software center e scegliere il disco: il core copia i volumi con rsync. Da riga di comando,
uno spostamento è una clonazione che sostituisce l'origine:

```sh
api-cli run cluster/clone-module --data '{"module":"cryptpad1","node":1,"replace":true,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

## Prima della prima configurazione

CryptPad richiede due nomi host, entrambi puntati al nodo:

- l'host principale, per esempio `cryptpad.example.org`. È quello che gli utenti aprono.
- l'host sandbox, per esempio `cryptpad-sandbox.example.org`. CryptPad carica da qui gli editor
  in frame isolati. Gli utenti non lo digitano mai.

I due nomi devono essere diversi. Basta un sottodominio. CryptPad rifiuta di funzionare senza
una sandbox separata: un editor compromesso non deve poter raggiungere le chiavi della pagina
principale.

Creare entrambi i record DNS prima di salvare con Let's Encrypt, e attendere che un resolver
pubblico risponda:

```sh
dig +short cryptpad-sandbox.example.org @8.8.8.8
```

Se si salva prima che il record esista, i resolver pubblici tengono in cache la risposta
`NXDOMAIN` fino a 30 minuti. Let's Encrypt inoltre blocca il nome per un'ora dopo 5 richieste
fallite. Se succede, attendere, oppure scegliere un nuovo nome host che nessuno abbia ancora
interrogato.

## Impostazioni

| Campo | Significato |
| --- | --- |
| Nome host principale | Dove gli utenti aprono CryptPad. Dex è servito su `https://<host>/dex`. |
| Nome host sandbox | Secondo nome host, deve essere diverso da quello principale. |
| Let's Encrypt | Richiede un certificato per entrambi i nomi. L'interruttore risulta attivo solo quando esistono entrambi i certificati. |
| Dominio utenti | Il dominio utenti NS8 usato per accedere. Obbligatorio. |
| Gruppo di accesso | Facoltativo. Solo i membri di questo gruppo possono accedere. Se vuoto, possono accedere tutti gli utenti del dominio. |
| Editor d'ufficio | Scarica gli editor Euro-Office. Comporta l'accettazione delle licenze Euro-Office e ONLYOFFICE. |
| Chiavi pubbliche degli amministratori | Account CryptPad che ricevono il pannello di amministrazione, una chiave per riga. |
| Accesso ospite | Le persone non autenticate possono aprire i documenti condivisi. Vedere [Ospiti](#ospiti). |
| Gli ospiti possono creare documenti | Le persone non autenticate possono creare documenti. |

I browser richiedono un certificato attendibile su entrambi i nomi. CryptPad apre il proprio
websocket da uno shared worker, e lì Chrome non applica l'eccezione per un certificato: con un
certificato autofirmato, il drive resta su "Caricamento drive". Senza Let's Encrypt, caricare
un certificato attendibile in **Certificati TLS**.

Gli editor d'ufficio vengono scaricati all'avvio successivo e conservati nel volume
`office-dist`. Il download è di diverse centinaia di MB e richiede alcuni minuti.

Il gruppo di accesso viene riletto ogni 15 minuti, e quando cambia il dominio utenti. Se non è
possibile leggere il gruppo, vengono mantenuti gli ultimi membri noti. Se il gruppo non esiste,
nessuno può accedere.

Ogni salvataggio riavvia CryptPad. Le persone connesse in quel momento lo vedono
ricollegarsi.

## Ospiti

In modo predefinito, chiunque possa raggiungere l'host principale può creare documenti senza
accedere. CryptPad li salva sul server, cifrati, e conserva la chiave nel link e nel browser. Un
documento che nessun account conserva viene eliminato dopo 90 giorni di inattività.

Due opzioni in **Autenticazione** limitano questo comportamento:

- **Gli ospiti possono creare documenti** disattivata: le persone non autenticate non possono
  creare documenti né conservarli nel drive del browser. Possono comunque aprire e modificare i
  documenti condivisi con loro.
- **Accesso ospite** disattivata: ogni applicazione chiede di accedere, anche da un link
  condiviso. I documenti non possono più essere condivisi con persone esterne al dominio
  utenti. Comprende anche la prima opzione.

CryptPad applica entrambe le opzioni nel browser. Nascondono le funzioni nell'uso normale. Un
client modificato può comunque salvare dati sul server. Gli utenti devono ricaricare CryptPad
per vedere la modifica.

Il pannello di amministrazione di CryptPad non ha queste opzioni. Il modulo le scrive in
`/cryptpad/customize/application_config.js`.

## Sicurezza dell'account

La pagina **Sicurezza** del modulo contiene queste opzioni. Ogni riquadro ha il proprio
pulsante **Salva**, e il salvataggio lascia invariati i campi della pagina Impostazioni.

Gli utenti del dominio utenti accedono tramite Dex con la password della directory. L'attributo
email non è necessario: Dex costruisce un indirizzo dal nome visualizzato e dal dominio.

In modo predefinito, il server conserva un seed delle chiavi per ogni account. Il reset di una
password nella directory mantiene i documenti, ma chi gestisce il server può tecnicamente
leggerli. Le opzioni seguenti cambiano questo comportamento.

### Codice monouso

Con **Richiedi un codice monouso** attiva, Dex chiede un codice di un'app di autenticazione
(Aegis, FreeOTP, Google Authenticator...) dopo la password della directory. All'accesso
successivo, ogni utente scansiona un codice QR e inserisce un primo codice. L'app mostra la voce
come `CryptPad <host>`.

Quando un utente perde l'app, inserire il suo nome di accesso in
**Reimposta un codice monouso** nella pagina Sicurezza, oppure eseguire il comando seguente.
Questo reimposta solo il codice monouso di Dex. Non tocca l'autenticazione a due fattori di
CryptPad degli account invitati:

```sh
api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'
```

L'utente scansiona un nuovo codice QR all'accesso successivo. Disattivare e riattivare
l'opzione mantiene i codici già configurati.

### Password CryptPad

Con **Password CryptPad** attiva, ogni utente del dominio utenti può aggiungere una password
CryptPad:

- Al primo accesso, CryptPad la propone subito dopo Dex, con il messaggio "Per maggiore
  sicurezza puoi aggiungere una password di CryptPad". Si può anche lasciare vuoto e
  continuare. Lasciando vuoto, l'account resta come prima.
- Gli utenti che hanno già un account, o che hanno lasciato vuoto, la impostano in seguito in
  **Impostazioni**, **Sicurezza e privacy**, **Modifica la tua password** di CryptPad,
  lasciando vuota "Password attuale".

Da quel momento, CryptPad la chiede dopo Dex, e il server non può più ricostruire le chiavi
dell'account.

- Una password CryptPad persa fa perdere i documenti. Nessuno può reimpostarla, e il reset
  della password della directory non serve.
- La password è facoltativa e individuale. Gli account che non ne impostano una continuano a
  funzionare come prima.
- Disattivare l'opzione non rimuove le password già impostate. Quegli utenti continuano a
  inserirla, e non possono più modificarla.
- Gli utenti con una password CryptPad possono anche attivare l'autenticazione a due fattori di
  CryptPad.

### Account invitati

Con **Account invitati** attiva, la pagina di accesso di CryptPad mostra il form con nome
utente e password accanto al pulsante del dominio utenti. La registrazione resta chiusa: solo i
link di invito creano account.

1. Un amministratore CryptPad apre **Amministrazione**, **Elenco utenti**.
2. Inserisce un nome e fa clic su **Crea link d'invito**.
3. Invia il link attraverso un canale qualsiasi. CryptPad non invia email.

Ogni link crea un solo account. La persona invitata sceglie un nome utente e una password. Una
password persa fa perdere i documenti. L'account si protegge con l'autenticazione a due fattori
di CryptPad in **Impostazioni**, **Sicurezza e privacy**.

Disattivare l'opzione nasconde il form di accesso. Gli account invitati conservano i loro
dati e possono ancora accedere da `https://<host>/login/#standard-login`.

### Autenticazione a due fattori di CryptPad

CryptPad ha una propria autenticazione a due fattori, che chiede la password CryptPad. Finché
**Password CryptPad** è disattivata, gli account del dominio utenti non ne hanno una, quindi il
riquadro è nascosto per loro. Finché è attiva, CryptPad mostra il riquadro a tutti gli account:
gli utenti del dominio utenti devono impostare la password CryptPad prima di attivare
l'autenticazione a due fattori, altrimenti risponde "Nome utente o password non validi".

Un utente del dominio utenti con una password CryptPad può attivare sia il codice monouso di
Dex sia l'autenticazione a due fattori di CryptPad. Inserisce allora due codici: quello di Dex
nella pagina di accesso, quello di CryptPad dopo la password CryptPad. La sua app mostra due
voci.

Quando un utente perde la sua app, CryptPad permette di disattivare l'autenticazione a due
fattori in due modi, testati con CryptPad 2026.10:

1. Con il codice di recupero che CryptPad ha mostrato una sola volta durante la
   configurazione: l'utente apre `https://<host>/recovery/`, inserisce nome utente e password,
   incolla il codice di recupero e fa clic su
   **Disabilita l'autenticazione a due fattori**. Arriva sul suo drive.
2. Senza il codice: nella stessa pagina, l'utente fa clic su
   **Ho dimenticato il codice di recupero**. CryptPad mostra un testo firmato che inizia con
   `"intent": "Disable TOTP"`. L'utente lo invia a un amministratore CryptPad, che apre
   **Amministrazione**, **Banca dati**, lo incolla in
   **Ripristino dell'autenticazione a due fattori** e fa clic su
   **Disabilita l'autenticazione a due fattori per questo account**. Il rapporto deve indicare
   "Verifica della firma riuscita: true". Fare poi clic su **Disabilita**, e su
   **Sei sicuro/a?** entro 3 secondi, altrimenti il pulsante ricompare e non succede nulla.
   CryptPad mostra **Successo**.

`reset-otp` non tocca nulla di tutto questo: cancella solo il codice monouso di Dex.

Il pannello di amministrazione di CryptPad può imporre l'autenticazione a due fattori a tutti gli account. Questo bloccherebbe
fuori gli account del dominio utenti senza password CryptPad, amministratori compresi. Il
modulo nasconde questo interruttore. Se è stato comunque impostato, il modulo lo annulla al
successivo avvio di CryptPad: riavviare il modulo dalla pagina Stato.

## Amministratori CryptPad

Il pannello di amministrazione di CryptPad imposta il limite di spazio, chiude il pulsante del
crowdfunding, mostra le statistiche dell'istanza e gestisce i ticket di supporto. Si raggiunge
dal menu dell'account.

Un utente lo ottiene quando la sua chiave di firma pubblica è nelle Impostazioni del modulo:

1. L'utente accede una volta. La chiave esiste solo dopo il primo accesso.
2. L'utente apre **Impostazioni** in CryptPad e copia la chiave di firma pubblica.
3. Incollarla in **Chiavi pubbliche degli amministratori** nelle Impostazioni del modulo, una
   chiave per riga.

Sono accettate sia la forma completa `[user@host/key=]` sia la sola chiave di 44 caratteri.

Il limite di spazio è di 50 MB per account in modo predefinito. Modificarlo nel pannello di
amministrazione di CryptPad, per tutti o per un singolo account. CryptPad lo conserva nei
propri dati, inclusi nel backup.

## Backup, ripristino, clonazione e spostamento

Il backup del modulo contiene i documenti, i file, gli account e i loro seed delle chiavi, e il
segreto OIDC. Senza il volume `data`, nessuno può più aprire i propri documenti.

### Ripristino

Let's Encrypt viene disattivato al ripristino: il DNS potrebbe non puntare ancora al nuovo
nodo. Riattivarlo in Impostazioni quando entrambi i nomi si risolvono verso il nodo.

Un ripristino accanto a un'origine in esecuzione produce due istanze con gli stessi nomi host,
vedere sotto.

### Clonazione e spostamento

Una clonazione o uno spostamento producono una copia identica: stessi nomi host, stesse
impostazioni, stessi documenti, e si avvia. Solo Let's Encrypt è disattivato. Riattivarlo in
Impostazioni quando entrambi i nomi si risolvono verso il nodo.

Finché un clone e la sua origine sono in esecuzione sullo stesso nodo con gli stessi nomi host,
Traefik ha due route per ciascun nome. Assegnare a uno dei due nuovi nomi host in
Impostazioni, oppure rimuoverlo.

### Dominio utenti assente dal cluster

Una copia mantiene un dominio utenti che non è nel cluster, e si avvia. Nessuno può accedere
finché il dominio non torna. Il modulo allora lo associa di nuovo e l'accesso funziona, senza
nulla da salvare.

## Disinstallazione

```sh
remove-module --no-preserve cryptpad1
```

Questo elimina i documenti. Eseguire prima un backup se potrebbero servire.

## Risoluzione dei problemi

**Il frame dell'editor mostra "this page may be temporarily unavailable" (questa pagina
potrebbe essere temporaneamente non disponibile).** L'host sandbox non ha un certificato
attendibile. Verificare che Let's Encrypt risulti attivo in Impostazioni. Se risulta
disattivato, la richiesta è fallita per uno dei nomi: esaminare l'errore del task, correggere
il DNS e salvare una sola volta.

**Dex mostra "Internal Server Error" dopo la password.** Leggere il log di Dex:

```sh
runagent -m cryptpad1 podman logs --since 15m dex-app
```

`missing following required attribute(s): ["displayName"]` significa che l'account non ha un
nome visualizzato. Impostarne uno nel dominio utenti, oppure usare un altro account.
`Invalid credentials` indica una password errata.

**Nessuno può accedere.** Controllare il gruppo di accesso in Impostazioni. Un gruppo che non
esiste non fa entrare nessuno. Anche un dominio utenti rimosso blocca tutti gli accessi:
ripristinarlo, oppure sceglierne uno nuovo in Impostazioni.

**Let's Encrypt fallisce con `NXDOMAIN` anche se il record esiste.** I resolver pubblici hanno
ancora in cache la vecchia risposta. Attendere 30 minuti dopo l'ultimo salvataggio fallito, poi
salvare una sola volta.

**Un utente riceve "Nome utente o password non validi" quando attiva l'autenticazione a due
fattori in CryptPad.** Quel riquadro chiede la password CryptPad. Gli account del dominio
utenti non ne hanno una, a meno che **Password CryptPad** sia attiva e ne impostino una. Usare
invece il codice monouso, oppure far impostare prima una password CryptPad. Il riquadro è
nascosto per loro finché **Password CryptPad** è disattivata, e mostrato finché è attiva.

**Un utente ha perso la sua app di autenticazione.** Per il codice monouso del dominio utenti,
usare **Reimposta un codice monouso** nella pagina Sicurezza. Per l'autenticazione a due
fattori di CryptPad, vedere
[Autenticazione a due fattori di CryptPad](#autenticazione-a-due-fattori-di-cryptpad): l'utente va su
`/recovery/`, con il codice di recupero o con il testo che un amministratore incolla in
**Amministrazione**, **Banca dati**, **Ripristino dell'autenticazione a due fattori**.

**Il pulsante Disabilita del Ripristino dell'autenticazione a due fattori non fa nulla.** Chiede
**Sei sicuro/a?** per soli 3 secondi. Fare di nuovo clic entro quel tempo.

**A tutti viene chiesto di configurare l'autenticazione a due fattori e nessuno può
proseguire.** L'autenticazione a due fattori è stata imposta a tutti gli account dal pannello
di amministrazione di CryptPad. Riavviare il modulo dalla pagina Stato: il modulo la annulla
all'avvio.

**`reset-otp` risponde "Questo utente non ha mai effettuato l'accesso a CryptPad".** Dex conosce
l'utente solo dopo un primo accesso, e il nome deve essere il nome di accesso (`uid` o
`sAMAccountName`), con le stesse maiuscole e minuscole. Non c'è nulla da reimpostare.

**Un utente ha dimenticato la password CryptPad, oppure una persona invitata ha dimenticato la
sua.** Nessuno può recuperare i documenti. I documenti che ha condiviso con altri restano
disponibili a quelle persone, che possono condividerli di nuovo con un nuovo account.
