# Architecture

[English](../architecture.md) · **Français** · [Español](../es/architecture.md) · [Italiano](../it/architecture.md) · [Deutsch](../de/architecture.md)

Cette page s'adresse aux développeurs et aux administrateurs qui déboguent le module.

## Réseau

Le module demande trois ports TCP, lus dans `TCP_PORTS` à chaque fois : un clonage ou une
restauration en reçoit de nouveaux. Traefik publie trois routes :

| Route | Hôte | Cible |
| --- | --- | --- |
| `<module_id>` | hôte principal | port principal de CryptPad |
| `<module_id>-sandbox` | hôte sandbox | port sandbox de CryptPad |
| `<module_id>-dex` | hôte principal, chemin `/dex` | Dex |

Toutes les routes redirigent HTTP vers HTTPS. CryptPad a besoin de HTTPS sur les deux origines.

## Composants

Un pod rootless exécute deux conteneurs, plus le conteneur d'infrastructure du pod :

- `cryptpad-app` : l'image officielle de CryptPad avec le
  [plugin SSO](https://github.com/cryptpad/sso) officiel ajouté, voir
  `cryptpad-app/Containerfile`.
- `dex-app` : [Dex](https://dexidp.io), un fournisseur OpenID Connect raccordé au domaine
  utilisateur NS8 via ldapproxy.

### Unités systemd

| Unité | Rôle |
| --- | --- |
| `cryptpad.service` | Le pod. |
| `cryptpad-app.service` | CryptPad. Prépare les volumes et le décret `RESTRICT_REGISTRATION` avant le démarrage. |
| `dex-app.service` | Dex. |
| `cryptpad-ldap-group.timer` | Exécute `cryptpad-apply-config` toutes les 15 minutes pour actualiser le groupe d'accès. |

`configure-module` active et redémarre le pod et les deux conteneurs par leur nom.

## Connexion

Par défaut, CryptPad est réglé sur le SSO uniquement (`enforced: true`, `cpPassword: false`).
À la première connexion, le serveur crée une graine de clé aléatoire pour le compte et la
conserve dans le volume `data`. Le navigateur dérive les clés du compte à partir de cette
graine et du mot de passe CryptPad, vide par défaut. Un changement de mot de passe dans le
domaine utilisateur ne change pas les clés.

`CRYPTPAD_PASSWORD=yes` définit `cpPassword: true` avec `forceCpPassword: false` : un compte SSO
peut ajouter un mot de passe CryptPad depuis ses paramètres. Le serveur enregistre alors
`password: true` pour le compte et le demande après Dex. Le module ne permet pas d'annuler
cela.

`CRYPTPAD_LOCAL_ACCOUNTS=yes` définit `enforced: false`. Le formulaire de mot de passe
réapparaît, et CryptPad accepte les liens d'invitation. L'inscription reste fermée par le
décret ci-dessous.

`DEX_OTP=yes` ajoute un authentificateur TOTP et `sessions` à la configuration de Dex, et
`DEX_SESSIONS_ENABLED=true` à son environnement : Dex refuse une section `mfa` sans cela. Dex
conserve les secrets dans `user_identity.mfa_secrets` dans `dex.db`. L'action `reset-otp` vide
cette colonne, car l'image de Dex n'a pas de client d'API et son API gRPC est désactivée.

L'image modifie `www/settings/inner.js` pour masquer le bloc 2FA de CryptPad aux comptes SSO
quand `cpPassword` est désactivé. Ce bloc demande le mot de passe CryptPad, que ces comptes
n'ont pas. `application_config.js` masque l'interrupteur « force 2FA » du panneau
d'administration, et `cryptpad-prepare-volumes` ajoute `ENFORCE_MFA false` quand le dernier
décret de ce type vaut true.

CryptPad identifie un compte SSO par le claim `sub` de Dex. Ce claim contient l'id du
connecteur, qui est fixé à `ldap`. Le changer rendrait tous les comptes orphelins.

L'imposition du SSO ne fait que masquer le formulaire de mot de passe. Le module écrit aussi le
décret `RESTRICT_REGISTRATION` : le serveur refuse donc les comptes avec un mot de passe local.

Dex lit les utilisateurs via ldapproxy. L'attribut de connexion est `uid` pour OpenLDAP et
`sAMAccountName` pour Samba. Le nom vient de `displayName`, que Dex exige alors. Dex exige
aussi un email : le module en construit un à partir de l'identifiant et du nom de domaine, car
CryptPad ne l'utilise pas. Le groupe d'accès devient un filtre LDAP sur les membres.

## Fichiers de configuration

`bin/cryptpad-apply-config` écrit tous les fichiers générés. Il est exécuté par
`configure-module`, l'événement `user-domain-changed`, la minuterie du groupe d'accès et la
mise à jour du module. Il ne réécrit un fichier que si son contenu change, et ne redémarre que
le conteneur dont les fichiers ont changé.

| Fichier | Contenu |
| --- | --- |
| `dex/config.yaml` | Émetteur, connecteur LDAP, filtre du groupe d'accès. |
| `cryptpad/config.js`, `cryptpad/infra.js` | Origines, chemins, clés des administrateurs. |
| `cryptpad/sso.js` | Paramètres du plugin SSO. Ignore la vérification TLS vers Dex quand Let's Encrypt est désactivé. |
| `cryptpad/application_config.js` | Options des invités, monté sur `/cryptpad/customize/application_config.js`. |
| `secrets/dex.env`, `secrets/cryptpad.env` | Secret du client OIDC et mot de passe de liaison LDAP. |

`create-module` génère une seule fois le secret du client OIDC dans `secrets/oidc.env`, en mode
0600. Il n'est jamais régénéré : Dex et CryptPad doivent avoir le même.

## État de Let's Encrypt

`TRAEFIK_LETS_ENCRYPT` n'est écrit qu'après la réussite de `set_route` pour toutes les routes.
Il ne vaut donc `True` que lorsque les deux certificats existent. `get-configuration` vérifie
aussi que les deux routes Traefik ont `lets_encrypt` activé sur l'hôte configuré. Le module a
`routeadm` sur Traefik, pas `certadm`. Il ne peut donc pas appeler `get-certificate`.

La restauration, le clonage et le déplacement définissent d'abord `TRAEFIK_LETS_ENCRYPT` à
`False`, et appellent `configure-module` avec `lets_encrypt: false`.

## Sauvegarde et restauration

`etc/state-include.conf` inclut `state/secrets/oidc.env` et les volumes `blob`, `block`, `data`
et `datastore`.

Le label `org.nethserver.volumes` liste `blob`, `data` et `datastore` : le core peut donc les
placer sur un disque supplémentaire à l'installation.

`dex-data` est sauvegardé : son `dex.db` contient les secrets des codes à usage unique. Sans
lui, une restauration permettrait à la première personne disposant d'un mot de passe
utilisateur d'enrôler un nouvel authentificateur. Il contient aussi les sessions et les clés de
signature, ce qui signifie seulement que les utilisateurs se reconnectent après une
restauration.

Non sauvegardés : `customize` (reconstruit à chaque démarrage), `office-dist` et `office-conf`
(téléchargés à nouveau).

`restore-module/06copyenv` copie les paramètres depuis l'environnement de la sauvegarde.
`restore-module/50configure` et `clone-module/50configure` partagent
`pypkg/cryptpad_copy.py`. Il exécute `configure-module` avec tous les paramètres de la source
et `lets_encrypt: false`. Une source qui n'a jamais été configurée donne une copie non
configurée.

`configure-module` accepte les noms d'hôte enregistrés même quand une autre instance les
utilise, et le domaine utilisateur enregistré même s'il n'est pas dans le cluster. Une nouvelle
valeur est toujours vérifiée.

Sans le domaine, `cryptpad-apply-config` écrit une configuration Dex qui ne correspond à
personne. Les services démarrent donc. Le core refuse de lier un domaine absent :
`cryptpad-domain-changed` le lie quand il revient, puis applique les paramètres. Il s'exécute
sur `service-ldap-changed` (un domaine interne revient) et sur `user-domain-changed` (un
domaine externe).

## Actions

| Action | Rôle |
| --- | --- |
| `configure-module` | Valider, écrire l'environnement, définir les routes, lier le domaine utilisateur, écrire les fichiers, démarrer les services. |
| `get-configuration` | Relire les paramètres, avec l'état réel de Let's Encrypt. |
| `create-module` | Générer le secret du client OIDC. |
| `clone-module`, `restore-module` | Copier les paramètres, désactiver Let's Encrypt, configurer. |
| `destroy-module` | Libérer la liaison au domaine utilisateur. |

La page Paramètres liste les groupes d'un domaine utilisateur avec l'action de cluster
`list-domain-groups`.

## Versions

`build-images.sh` épingle CryptPad, le plugin SSO, Dex, Node.js et Corepack. Renovate les lit.
CryptPad et le plugin SSO évoluent ensemble. Leurs mises à jour ne sont donc pas fusionnées
automatiquement.
