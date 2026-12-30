# ns8-cryptpad

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · **Italiano** · [Deutsch](README.de.md)

[CryptPad](https://cryptpad.org) per [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad è una suite per ufficio collaborativa e cifrata: documenti, fogli di calcolo,
presentazioni, kanban, moduli, lavagna. Gli editor Euro-Office, facoltativi, aprono i file
Word, Excel e PowerPoint.

Gli utenti accedono con il proprio account del dominio utenti NS8. Quando un amministratore
reimposta una password nel dominio utenti, l'utente conserva tutti i suoi documenti. Alcune
opzioni aggiungono un codice monouso, una password CryptPad, oppure account su invito per
persone esterne al dominio utenti: vedere [Sicurezza dell'account](#sicurezza-dellaccount).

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

CryptPad richiede due nomi host che puntano al nodo. Quello principale serve l'applicazione e
il materiale delle chiavi. Quello sandbox serve gli editor in frame isolati.

## Documentazione

- [Guida per l'amministratore](docs/it/admin-guide.md): installazione, configurazione, ospiti,
  sicurezza dell'account, amministratori CryptPad, backup e ripristino, risoluzione dei
  problemi.
- [Guida utente](docs/it/user-guide.md): per chi usa CryptPad. Accesso, condivisione, cosa succede
  senza un account.
- [Architettura](docs/it/architecture.md): flusso di accesso, seed delle chiavi, container, unità,
  azioni.

## Avvio rapido

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

I documenti possono essere collocati su un disco aggiuntivo del nodo, scelto
all'installazione: vedere la [Guida per l'amministratore](docs/it/admin-guide.md#disco-aggiuntivo).

Il comando stampa il nome dell'istanza, per esempio `cryptpad1`. Creare prima un record DNS per
entrambi i nomi host, poi compilare la pagina Impostazioni, oppure:

```sh
api-cli run module/cryptpad1/configure-module --data '{"host": "cryptpad.example.org", "sandbox_host": "cryptpad-sandbox.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "office": false, "guest_creation": true, "guest_access": true}'
```

Creare i record DNS prima del primo salvataggio con Let's Encrypt. Una richiesta fallita resta
in cache come `NXDOMAIN` nei resolver pubblici fino a 30 minuti. Let's Encrypt inoltre blocca
un nome host per un'ora dopo 5 richieste fallite.

Il server conserva un seed delle chiavi per ogni account, così il reset di una password
mantiene i documenti. Il rovescio: chi gestisce il server può tecnicamente leggere i
documenti. I dati sono cifrati a riposo, ma non sono cifrati end-to-end rispetto al gestore del
server. Informare gli utenti, oppure attivare **Password CryptPad** perché possano
aggiungerne una.

## Sicurezza dell'account

Tre opzioni nella pagina **Sicurezza** del modulo. Sono disattivate in modo predefinito e
funzionano insieme. In `configure-module` sono i booleani facoltativi `otp`,
`cryptpad_password` e `local_accounts`.

| Opzione | Cosa fa | Se la password o il telefono vanno persi |
| --- | --- | --- |
| Codice monouso | Dex chiede un codice di un'app di autenticazione dopo la password della directory. Il codice QR compare all'accesso successivo. | Reimpostare il codice nella pagina **Sicurezza**. I documenti sono conservati. |
| Password CryptPad | Gli utenti del dominio utenti possono aggiungere una password CryptPad: ai nuovi utenti viene proposta al primo accesso, quelli esistenti la impostano in **Impostazioni**, **Sicurezza e privacy** di CryptPad, lasciando vuota "Password attuale". Il server non può più leggere i loro documenti. | Una password CryptPad persa fa perdere i documenti. Nessuno può reimpostarla. |
| Account invitati | Un amministratore CryptPad crea link di invito monouso in **Amministrazione**, **Elenco utenti**, per persone esterne al dominio utenti. La registrazione aperta resta chiusa. | Una password persa fa perdere i documenti. |

Esistono due tipi di autenticazione a due fattori, con due codici nell'app di autenticazione:

- **Codice monouso di Dex**: richiesto dalla pagina di accesso, per gli account del dominio
  utenti. Il reset nella pagina **Sicurezza**, oppure
  `api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'`, cancella solo questo.
- **Autenticazione a due fattori di CryptPad**: attivata da ogni utente in **Impostazioni**,
  **Sicurezza e privacy** di CryptPad. Chiede la password CryptPad, quindi è adatta agli account
  invitati. Con **Password CryptPad** disattivata, è nascosta per gli account del dominio
  utenti. Con l'opzione attivata, la vedono, ma devono prima impostare la propria password
  CryptPad, altrimenti risponde "Nome utente o password non validi".

Un utente del dominio utenti che ha una password CryptPad può attivare entrambe: inserisce
allora il codice Dex nella pagina di accesso e il codice CryptPad dopo la password CryptPad. Di
solito il solo codice Dex è sufficiente.

Per rimuovere l'autenticazione a due fattori di CryptPad di un utente che ha perso la sua app:

1. L'utente apre `https://<host>/recovery/`, inserisce nome utente e password, poi il codice di
   recupero che CryptPad ha mostrato una sola volta quando ha attivato l'autenticazione a due
   fattori.
2. Senza il codice di recupero, fa clic su **Ho dimenticato il codice di recupero** nella
   stessa pagina e invia il testo mostrato a un amministratore CryptPad.
3. L'amministratore apre **Amministrazione**, **Banca dati**, incolla il testo in
   **Ripristino dell'autenticazione a due fattori**, fa clic su
   **Disabilita l'autenticazione a due fattori per questo account**, poi su **Disabilita** e
   **Sei sicuro/a?** entro 3 secondi.

L'interruttore di amministrazione di CryptPad che impone l'autenticazione a due fattori a tutti
è nascosto: bloccherebbe fuori gli account senza password CryptPad, amministratori compresi. Se
è stato comunque impostato, riavviare il modulo dalla pagina Stato e viene annullato.

Disattivare **Password CryptPad** non rimuove le password già impostate. Disattivare
**Account invitati** nasconde il form di accesso, ma le persone invitate possono ancora
accedere da `https://<host>/login/#standard-login`.

Il campo email del dominio utenti non è necessario. Dex costruisce un indirizzo dal nome
visualizzato e dal dominio. CryptPad non lo usa.

Altri dettagli nella [Guida per l'amministratore](docs/it/admin-guide.md#sicurezza-dellaccount).

## Limiti noti

- I browser richiedono un certificato attendibile su entrambi i nomi host. Con un certificato
  autofirmato, il drive resta su "Caricamento drive" in Chrome.
- Dex richiede l'attributo `displayName`. L'account predefinito `Administrator` di un dominio
  Samba non lo ha e non può accedere. Usare un account normale.
- Le opzioni per gli ospiti agiscono solo nel browser. Un client modificato può comunque
  salvare dati sul server. Lo stesso vale per gli interruttori nascosti dell'autenticazione a
  due fattori di CryptPad.
- `reset-otp` richiede l'esatto nome di accesso, con le stesse maiuscole e minuscole, di un
  utente che ha effettuato l'accesso almeno una volta.
- Euro-Office scarica diverse centinaia di MB al primo avvio dopo l'attivazione.

## Test

I test Robot Framework in [tests/](tests/) vengono eseguiti nella CI su un nodo NS8 nuovo.
Installano il modulo, verificano che un dominio utenti sconosciuto venga rifiutato, rileggono
la configurazione, verificano le opzioni di sicurezza dell'account e `reset-otp`, poi
rimuovono il modulo. I documenti e Let's Encrypt non sono coperti: richiedono un nome DNS
pubblico. Verificarli a mano su un nodo.

Eseguire la suite sul proprio nodo con:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```

I test unitari in [tests/unit/](tests/unit/) verificano chi può accedere, su OpenLDAP e Active Directory, e i file che il modulo scrive per Dex e CryptPad. Richiedono solo podman e vengono eseguiti con Python 3.11 e 3.13, come il core NS8:

```sh
tests/unit/run.sh
```

## Traduzioni

L'interfaccia è tradotta in inglese, francese, italiano, tedesco, spagnolo, portoghese,
portoghese brasiliano e basco, in `ui/public/i18n/<lang>/translation.json`. Questo README e le
pagine di `docs/` sono tradotti in francese, spagnolo, italiano e tedesco, in
`README.<lang>.md` e `docs/<lang>/`.
