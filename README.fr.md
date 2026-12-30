# ns8-cryptpad

[English](README.md) · **Français** · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

[CryptPad](https://cryptpad.org) pour [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad est une suite bureautique collaborative chiffrée : documents, tableurs, présentations,
kanban, formulaires, tableau blanc. Les éditeurs Euro-Office, facultatifs, ouvrent les fichiers
Word, Excel et PowerPoint.

Les personnes se connectent avec leur compte du domaine utilisateur NS8. Quand un
administrateur réinitialise un mot de passe dans le domaine utilisateur, l'utilisateur conserve
tous ses documents. Des options ajoutent un code à usage unique, un mot de passe CryptPad, ou
des comptes sur invitation pour les personnes extérieures au domaine utilisateur : voir
[Sécurité des comptes](#sécurité-des-comptes).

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

CryptPad a besoin de deux noms d'hôte qui pointent vers le nœud. Le principal sert
l'application et le matériel cryptographique. Celui du bac à sable (sandbox) sert les éditeurs
dans des cadres isolés.

## Documentation

- [Guide de l'administrateur](docs/fr/admin-guide.md) : installation, configuration, invités,
  sécurité des comptes, administrateurs CryptPad, sauvegarde et restauration, dépannage.
- [Guide de l'utilisateur](docs/fr/user-guide.md) : pour les personnes qui utilisent CryptPad.
  Connexion, partage, ce qui se passe sans compte.
- [Architecture](docs/fr/architecture.md) : parcours de connexion, graines de clés, conteneurs,
  unités, actions.

## Démarrage rapide

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Les documents peuvent être placés sur un disque supplémentaire du nœud, choisi à
l'installation : voir le [Guide de l'administrateur](docs/fr/admin-guide.md#disque-supplémentaire).

La commande affiche le nom de l'instance, par exemple `cryptpad1`. Créez d'abord un
enregistrement DNS pour les deux noms d'hôte, puis remplissez la page Paramètres, ou exécutez :

```sh
api-cli run module/cryptpad1/configure-module --data '{"host": "cryptpad.example.org", "sandbox_host": "cryptpad-sandbox.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "office": false, "guest_creation": true, "guest_access": true}'
```

Créez les enregistrements DNS avant le premier enregistrement des paramètres avec Let's
Encrypt. Une demande échouée reste en cache sous forme de `NXDOMAIN` chez les résolveurs
publics, jusqu'à 30 minutes. Let's Encrypt bloque aussi un nom d'hôte pendant une heure
après 5 demandes échouées.

Le serveur conserve une graine de clé pour chaque compte. Une réinitialisation de mot de passe
garde donc les documents. La contrepartie : l'exploitant du serveur peut techniquement lire les
documents. Les données sont chiffrées au repos, mais elles ne sont pas chiffrées de bout en
bout vis-à-vis de l'exploitant du serveur. Prévenez vos utilisateurs, ou activez
**Mot de passe CryptPad** pour qu'ils puissent en ajouter un.

## Sécurité des comptes

Trois options sur la page **Sécurité** du module. Elles sont désactivées par défaut et
fonctionnent ensemble. Dans `configure-module`, ce sont les booléens facultatifs `otp`,
`cryptpad_password` et `local_accounts`.

| Option | Ce qu'elle fait | Si le mot de passe ou le téléphone est perdu |
| --- | --- | --- |
| Code à usage unique | Dex demande un code d'une application d'authentification après le mot de passe de l'annuaire. Le code QR s'affiche à la connexion suivante. | Réinitialisez le code sur la page **Sécurité**. Les documents sont conservés. |
| Mot de passe CryptPad | Les utilisateurs du domaine utilisateur peuvent ajouter un mot de passe CryptPad : il est proposé aux nouveaux utilisateurs à leur première connexion. Les utilisateurs existants le définissent dans les **Préférences** de CryptPad, **Sécurité et confidentialité**, en laissant « Mot de passe actuel » vide. Le serveur ne peut alors plus lire leurs documents. | Un mot de passe CryptPad perdu fait perdre les documents. Personne ne peut le réinitialiser. |
| Comptes invités | Un administrateur CryptPad crée des liens d'invitation à usage unique dans **Administration**, **Registre utilisateur·ices**, pour les personnes extérieures au domaine utilisateur. L'inscription libre reste fermée. | Un mot de passe perdu fait perdre les documents. |

Il existe deux sortes d'authentification à deux facteurs, avec deux codes dans l'application
d'authentification :

- **Code à usage unique de Dex** : demandé par la page de connexion, pour les comptes du domaine
  utilisateur. La réinitialisation sur la page **Sécurité**, ou
  `api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'`, n'efface que celui-ci.
- **Double authentification de CryptPad** : activée par chaque utilisateur dans les
  **Préférences** de CryptPad, **Sécurité et confidentialité**. Elle demande le mot de passe
  CryptPad : elle convient donc aux comptes invités. Quand **Mot de passe CryptPad** est
  désactivé, elle est masquée pour les comptes du domaine utilisateur. Quand l'option est
  activée, ils la voient, mais doivent d'abord définir leur mot de passe CryptPad, sinon elle
  répond « Nom d'utilisateur·ice ou mot de passe invalide ».

Un utilisateur du domaine utilisateur qui a un mot de passe CryptPad peut activer les deux : il
saisit alors le code Dex sur la page de connexion et le code CryptPad après son mot de passe
CryptPad. Le code Dex seul suffit généralement.

Pour retirer la double authentification CryptPad d'un utilisateur qui a perdu son
application :

1. L'utilisateur ouvre `https://<host>/recovery/`, saisit son nom d'utilisateur et son mot de
   passe, puis le code de récupération que CryptPad a affiché une seule fois quand il a activé
   la double authentification.
2. Sans le code de récupération, il clique sur **Code de récupération oublié** sur la même page
   et envoie le texte affiché à un administrateur CryptPad.
3. L'administrateur ouvre **Administration**, **Base de données**, colle ce texte dans
   **Récupération 2FA**, clique sur **Désactiver 2FA pour ce compte**, puis sur **Désactiver**
   et **Êtes-vous sûr·e ?** dans les 3 secondes.

L'interrupteur d'administration CryptPad qui impose la double authentification à tous est
masqué : il bloquerait les comptes sans mot de passe CryptPad, administrateurs compris. S'il a
quand même été activé, redémarrez le module depuis la page État pour l'annuler.

La désactivation de **Mot de passe CryptPad** ne supprime pas les mots de passe déjà définis.
La désactivation de **Comptes invités** masque le formulaire, mais les personnes invitées
peuvent toujours se connecter depuis `https://<host>/login/#standard-login`.

Le champ email du domaine utilisateur n'est pas nécessaire. Dex construit une adresse à partir
du nom affiché et du domaine. CryptPad ne l'utilise pas.

Plus de détails dans le [Guide de l'administrateur](docs/fr/admin-guide.md#sécurité-des-comptes).

## Limites connues

- Les navigateurs ont besoin d'un certificat de confiance sur les deux noms d'hôte. Avec un
  certificat autosigné, le drive reste bloqué sur « Chargement du drive » dans Chrome.
- Dex a besoin de l'attribut `displayName`. Le compte intégré `Administrator` d'un domaine
  Samba n'en a pas et ne peut pas se connecter. Utilisez un compte ordinaire.
- Les options d'invités n'agissent que dans le navigateur. Un client modifié peut toujours
  stocker des données sur le serveur. Il en va de même pour les interrupteurs de double
  authentification de CryptPad qui sont masqués.
- `reset-otp` a besoin de l'identifiant exact, avec la même casse, d'un utilisateur qui s'est
  déjà connecté une fois.
- Euro-Office télécharge plusieurs centaines de MB au premier démarrage après son activation.

## Tests

Les tests Robot Framework de [tests/](tests/) s'exécutent en CI sur un nœud NS8 vierge. Ils
installent le module, vérifient qu'un domaine utilisateur inconnu est refusé, relisent la
configuration, vérifient les options de sécurité des comptes et `reset-otp`, puis suppriment le
module. Les documents et Let's Encrypt ne sont pas couverts : ils nécessitent un nom DNS
public. Testez-les à la main sur un nœud.

Lancez la suite sur votre propre nœud avec :

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```

Les tests unitaires de [tests/unit/](tests/unit/) vérifient qui peut se connecter, sur OpenLDAP et Active Directory, et les fichiers que le module écrit pour Dex et CryptPad. Ils ne nécessitent que podman et s'exécutent avec Python 3.11 et 3.13, comme le core NS8 :

```sh
tests/unit/run.sh
```

## Traductions

L'interface est traduite en anglais, français, italien, allemand, espagnol, portugais,
portugais du Brésil et basque, dans `ui/public/i18n/<lang>/translation.json`. Ce README et les
pages de `docs/` sont traduits en français, espagnol, italien et allemand, dans
`README.<lang>.md` et `docs/<lang>/`.
