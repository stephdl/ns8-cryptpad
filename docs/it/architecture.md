# Architettura

[English](../architecture.md) · [Français](../fr/architecture.md) · [Español](../es/architecture.md) · **Italiano** · [Deutsch](../de/architecture.md)

Questa pagina è per gli sviluppatori e per gli amministratori che fanno il debug del modulo.

## Rete

Il modulo richiede tre porte TCP, lette ogni volta da `TCP_PORTS`: una clonazione o un
ripristino ne ricevono di nuove. Traefik pubblica tre route:

| Route | Host | Destinazione |
| --- | --- | --- |
| `<module_id>` | host principale | porta principale di CryptPad |
| `<module_id>-sandbox` | host sandbox | porta sandbox di CryptPad |
| `<module_id>-dex` | host principale, percorso `/dex` | Dex |

Tutte le route reindirizzano HTTP verso HTTPS. CryptPad richiede HTTPS su entrambe le origini.

## Componenti

Un pod rootless esegue due container, oltre al container infra del pod:

- `cryptpad-app`: l'immagine ufficiale di CryptPad con l'aggiunta del
  [plugin SSO](https://github.com/cryptpad/sso) ufficiale, vedere `cryptpad-app/Containerfile`.
- `dex-app`: [Dex](https://dexidp.io), un provider OpenID Connect collegato al dominio utenti
  NS8 tramite ldapproxy.

### Unità systemd

| Unità | Ruolo |
| --- | --- |
| `cryptpad.service` | Il pod. |
| `cryptpad-app.service` | CryptPad. Prepara i volumi e il decreto `RESTRICT_REGISTRATION` prima dell'avvio. |
| `dex-app.service` | Dex. |
| `cryptpad-ldap-group.timer` | Esegue `cryptpad-apply-config` ogni 15 minuti per aggiornare il gruppo di accesso. |

`configure-module` abilita e riavvia il pod ed entrambi i container per nome.

## Accesso

CryptPad è impostato in modo predefinito sul solo SSO (`enforced: true`, `cpPassword: false`).
Al primo accesso il server crea un seed delle chiavi casuale per l'account e lo conserva nel
volume `data`. Il browser deriva le chiavi dell'account da quel seed e dalla password
CryptPad, vuota in modo predefinito. Un cambio di password nel dominio utenti non cambia le
chiavi.

`CRYPTPAD_PASSWORD=yes` imposta `cpPassword: true` con `forceCpPassword: false`: un account SSO
può aggiungere una password CryptPad dalle proprie impostazioni. Il server registra allora
`password: true` per l'account e la chiede dopo Dex. Dal modulo questo non si può annullare.

`CRYPTPAD_LOCAL_ACCOUNTS=yes` imposta `enforced: false`. Il form con la password ricompare, e
CryptPad accetta i link di invito. La registrazione resta chiusa grazie al decreto descritto
sotto.

`DEX_OTP=yes` aggiunge alla configurazione di Dex un autenticatore TOTP e `sessions`, e al suo
ambiente `DEX_SESSIONS_ENABLED=true`: senza, Dex rifiuta una sezione `mfa`. Dex conserva i
segreti in `user_identity.mfa_secrets` in `dex.db`. L'azione `reset-otp` svuota quella colonna,
perché l'immagine di Dex non ha un client API e la sua API gRPC è disattivata.

L'immagine applica una patch a `www/settings/inner.js` per nascondere il riquadro 2FA di
CryptPad agli account SSO quando `cpPassword` è disattivata. Il riquadro chiede la password
CryptPad, che questi account non hanno. `application_config.js` nasconde l'interruttore "force
2FA" del pannello di amministrazione, e `cryptpad-prepare-volumes` aggiunge
`ENFORCE_MFA false` quando l'ultimo decreto di questo tipo è true.

CryptPad identifica un account SSO tramite il claim `sub` di Dex. Il claim contiene l'id del
connettore, che è fissato a `ldap`. Cambiarlo renderebbe orfani tutti gli account.

L'imposizione dell'SSO nasconde solo il form con la password. Il modulo scrive anche il
decreto `RESTRICT_REGISTRATION`, così il server rifiuta gli account con una password locale.

Dex legge gli utenti tramite ldapproxy. L'attributo di accesso è `uid` per OpenLDAP e
`sAMAccountName` per Samba. Il nome viene da `displayName`, che Dex quindi richiede. Dex
richiede anche un'email: il modulo ne costruisce una dal nome di accesso e dal nome del
dominio, perché CryptPad non la usa. Il gruppo di accesso diventa un filtro LDAP sui membri.

## File di configurazione

`bin/cryptpad-apply-config` scrive tutti i file generati. Viene eseguito da
`configure-module`, dall'evento `user-domain-changed`, dal timer del gruppo di accesso e
dall'aggiornamento del modulo. Riscrive un file solo quando il suo contenuto cambia, e riavvia
solo il container i cui file sono cambiati.

| File | Contenuto |
| --- | --- |
| `dex/config.yaml` | Issuer, connettore LDAP, filtro del gruppo di accesso. |
| `cryptpad/config.js`, `cryptpad/infra.js` | Origini, percorsi, chiavi degli amministratori. |
| `cryptpad/sso.js` | Impostazioni del plugin SSO. Salta il controllo TLS verso Dex quando Let's Encrypt è disattivato. |
| `cryptpad/application_config.js` | Opzioni per gli ospiti, montato su `/cryptpad/customize/application_config.js`. |
| `secrets/dex.env`, `secrets/cryptpad.env` | Client secret OIDC e password di bind LDAP. |

`create-module` genera il client secret OIDC una sola volta in `secrets/oidc.env`, con permessi
0600. Non viene mai rigenerato: Dex e CryptPad devono concordare su di esso.

## Stato di Let's Encrypt

`TRAEFIK_LETS_ENCRYPT` viene scritto solo dopo che `set_route` è riuscito per tutte le route,
quindi è `True` solo quando esistono entrambi i certificati. `get-configuration` verifica
inoltre che entrambe le route di Traefik abbiano `lets_encrypt` impostato sull'host
configurato. Il modulo ha `routeadm` su Traefik, non `certadm`, quindi non può chiamare
`get-certificate`.

Il ripristino, la clonazione e lo spostamento impostano prima `TRAEFIK_LETS_ENCRYPT` a `False`,
e chiamano `configure-module` con `lets_encrypt: false`.

## Backup e ripristino

`etc/state-include.conf` include `state/secrets/oidc.env` e i volumi `blob`, `block`, `data` e
`datastore`.

L'etichetta `org.nethserver.volumes` elenca `blob`, `data` e `datastore`, così il core può
collocarli su un disco aggiuntivo all'installazione.

`dex-data` è incluso nel backup: il suo `dex.db` contiene i segreti dei codici monouso. Senza,
dopo un ripristino la prima persona con la password di un utente potrebbe registrare un nuovo
autenticatore. Contiene anche sessioni e chiavi di firma, il che significa solo che gli utenti
accedono di nuovo dopo un ripristino.

Non inclusi nel backup: `customize` (ricostruito a ogni avvio), `office-dist` e `office-conf`
(scaricati di nuovo).

`restore-module/06copyenv` copia le impostazioni dall'ambiente del backup.
`restore-module/50configure` e `clone-module/50configure` condividono
`pypkg/cryptpad_copy.py`. Questo esegue `configure-module` con tutte le impostazioni
dell'origine e `lets_encrypt: false`. Un'origine mai configurata produce una copia non
configurata.

`configure-module` accetta i nomi host salvati anche quando un'altra istanza li usa, e il
dominio utenti salvato anche quando non è nel cluster. Un valore nuovo viene comunque
controllato.

Senza il dominio, `cryptpad-apply-config` scrive una configurazione di Dex che non corrisponde
a nessuno, così i servizi si avviano. Il core rifiuta di associare un dominio mancante:
`cryptpad-domain-changed` lo associa quando ritorna, poi applica le impostazioni. Viene
eseguito su `service-ldap-changed` (ritorna un dominio interno) e su `user-domain-changed` (uno
esterno).

## Azioni

| Azione | Ruolo |
| --- | --- |
| `configure-module` | Convalida, scrive l'ambiente, imposta le route, associa il dominio utenti, scrive i file, avvia i servizi. |
| `get-configuration` | Rilegge le impostazioni, con lo stato reale di Let's Encrypt. |
| `create-module` | Genera il client secret OIDC. |
| `clone-module`, `restore-module` | Copia le impostazioni, disattiva Let's Encrypt, configura. |
| `destroy-module` | Rilascia l'associazione al dominio utenti. |

La pagina Impostazioni elenca i gruppi di un dominio utenti con l'azione di cluster
`list-domain-groups`.

## Versioni

`build-images.sh` fissa le versioni di CryptPad, del plugin SSO, di Dex, di Node.js e di
Corepack. Renovate le legge. CryptPad e il plugin SSO si aggiornano insieme, quindi i loro
aggiornamenti non vengono uniti automaticamente.
