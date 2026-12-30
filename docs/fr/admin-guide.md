# Guide de l'administrateur

[English](../admin-guide.md) · **Français** · [Español](../es/admin-guide.md) · [Italiano](../it/admin-guide.md) · [Deutsch](../de/admin-guide.md)

Ce guide s'adresse à l'administrateur NS8 qui installe et exploite CryptPad.

## Installation

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Le module a besoin d'un domaine utilisateur sur le cluster, OpenLDAP ou Samba. Créez-en d'abord
un dans **Domains and users** (domaines et utilisateurs).

### Disque supplémentaire

Les documents peuvent se trouver sur un disque supplémentaire du nœud. Quand le nœud en a un, la
fenêtre d'installation permet de choisir un disque pour trois volumes :

| Volume | Contenu |
| --- | --- |
| `datastore` | Les documents chiffrés. Il contient l'essentiel des données. |
| `blob` | Les fichiers téléversés. |
| `data` | Les graines de clés des comptes, les épinglages, les décrets et l'archive des documents supprimés. |

Sans `data`, personne ne peut rouvrir ses documents. Placez-le sur un disque aussi fiable que
les autres. Les autres volumes restent sur le disque par défaut, car ils sont petits.

En ligne de commande, indiquez le point de montage du disque pour chaque volume :

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/cryptpad:latest","node":1,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

Le choix se fait à la création de l'instance. Une instance installée avant cette option garde
`data` sur le disque par défaut. Pour placer une instance sur un autre disque, déplacez-la dans
le Software center (centre logiciel) et choisissez le disque : le core copie les volumes avec
rsync. En ligne de commande, un déplacement est un clonage qui remplace la source :

```sh
api-cli run cluster/clone-module --data '{"module":"cryptpad1","node":1,"replace":true,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

## Avant la première configuration

CryptPad a besoin de deux noms d'hôte, qui pointent tous les deux vers le nœud :

- l'hôte principal, par exemple `cryptpad.example.org`. C'est celui que les personnes ouvrent.
- l'hôte du bac à sable (sandbox), par exemple `cryptpad-sandbox.example.org`. CryptPad y charge
  les éditeurs dans des cadres isolés. Personne ne le saisit jamais.

Les deux noms doivent être différents. Un sous-domaine suffit. CryptPad refuse de fonctionner
sans bac à sable séparé : un éditeur compromis ne doit pas pouvoir atteindre les clés de la
page principale.

Créez les deux enregistrements DNS avant d'enregistrer avec Let's Encrypt, et attendez qu'un
résolveur public réponde :

```sh
dig +short cryptpad-sandbox.example.org @8.8.8.8
```

Si vous enregistrez avant que l'enregistrement DNS existe, les résolveurs publics mettent en
cache la réponse `NXDOMAIN`, jusqu'à 30 minutes. Let's Encrypt bloque aussi le nom
pendant une heure après 5 demandes échouées. Dans ce cas, attendez, ou choisissez un nouveau
nom d'hôte que personne n'a encore interrogé.

## Paramètres

| Champ | Signification |
| --- | --- |
| Nom d'hôte principal | L'adresse où les personnes ouvrent CryptPad. Dex est servi sur `https://<host>/dex`. |
| Nom d'hôte sandbox | Second nom d'hôte, qui doit être différent du principal. |
| Let's Encrypt | Demander un certificat pour les deux noms. L'interrupteur n'est affiché activé que lorsque les deux certificats existent. |
| Domaine utilisateur | Le domaine utilisateur NS8 utilisé pour la connexion. Obligatoire. |
| Groupe d'accès | Facultatif. Seuls les membres de ce groupe peuvent se connecter. S'il est vide, tous les utilisateurs du domaine sont admis. |
| Éditeurs bureautiques | Télécharger les éditeurs Euro-Office. Cela vaut acceptation des licences Euro-Office et ONLYOFFICE. |
| Clés publiques des administrateurs | Les comptes CryptPad qui obtiennent le panneau d'administration, une clé par ligne. |
| Accès invité | Les personnes non connectées peuvent ouvrir les documents partagés. Voir [Invités](#invités). |
| Les invités peuvent créer des documents | Les personnes non connectées peuvent créer des documents. |

Les navigateurs ont besoin d'un certificat de confiance sur les deux noms. CryptPad ouvre son
websocket depuis un shared worker, et Chrome n'y applique pas les exceptions de certificat :
avec un certificat autosigné, le drive reste bloqué sur « Chargement du drive ». Sans Let's
Encrypt, importez un certificat de confiance dans **TLS certificates** (certificats TLS).

Les éditeurs bureautiques sont téléchargés au démarrage suivant et conservés dans le volume
`office-dist`. Cela représente plusieurs centaines de MB et prend quelques minutes.

Le groupe d'accès est relu toutes les 15 minutes, et quand le domaine utilisateur change. Si le
groupe ne peut pas être lu, les derniers membres connus sont conservés. Si le groupe n'existe
pas, personne ne peut se connecter.

Chaque enregistrement redémarre CryptPad. Les personnes connectées à ce moment-là voient la
connexion se rétablir.

## Invités

Par défaut, toute personne qui atteint l'hôte principal peut créer des documents sans se
connecter. CryptPad les stocke chiffrés sur le serveur, et garde la clé dans le lien et dans le
navigateur. Un document qu'aucun compte ne conserve est supprimé après 90 jours sans activité.

Deux options sous **Authentification** limitent cela :

- **Les invités peuvent créer des documents** désactivé : les personnes non connectées ne
  peuvent pas créer de documents ni en conserver dans le drive de leur navigateur. Elles peuvent
  toujours ouvrir et modifier les documents partagés avec elles.
- **Accès invité** désactivé : chaque application demande de se connecter, même à partir d'un
  lien partagé. Les documents ne peuvent plus être partagés avec des personnes extérieures au
  domaine utilisateur. Cela couvre aussi la première option.

CryptPad applique les deux options dans le navigateur. Elles masquent les fonctions en usage
normal. Un client modifié peut toujours stocker des données sur le serveur. Il faut recharger
CryptPad pour voir le changement.

Le panneau d'administration de CryptPad ne propose pas ces options. Le module les écrit dans
`/cryptpad/customize/application_config.js`.

## Sécurité des comptes

La page **Sécurité** du module contient ces options. Chaque bloc a son propre bouton
**Enregistrer**, et l'enregistrement conserve les champs de la page Paramètres tels quels.

Les utilisateurs du domaine utilisateur se connectent via Dex avec leur mot de passe de
l'annuaire. L'attribut email n'est pas nécessaire : Dex construit une adresse à partir du nom
affiché et du domaine.

Par défaut, le serveur conserve une graine de clé pour chaque compte. Une réinitialisation de
mot de passe dans l'annuaire garde les documents, mais l'exploitant du serveur peut
techniquement les lire. Les options ci-dessous changent cela.

### Code à usage unique

Avec **Demander un code à usage unique** activé, Dex demande un code d'une application
d'authentification (Aegis, FreeOTP, Google Authenticator...) après le mot de passe de
l'annuaire. À la connexion suivante, chaque utilisateur scanne un code QR et saisit un premier
code. L'application affiche l'entrée sous le nom `CryptPad <host>`.

Quand un utilisateur perd l'application, saisissez son identifiant dans
**Réinitialiser un code à usage unique** sur la page Sécurité, ou exécutez la commande
ci-dessous. Elle ne réinitialise que le code à usage unique de Dex. Elle ne touche pas à la
double authentification CryptPad des comptes invités :

```sh
api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'
```

L'utilisateur scanne un nouveau code QR à la connexion suivante. Désactiver puis réactiver
l'option conserve les codes déjà configurés.

### Mot de passe CryptPad

Avec **Mot de passe CryptPad** activé, chaque utilisateur du domaine utilisateur peut ajouter un
mot de passe CryptPad :

- À sa première connexion, CryptPad le propose juste après Dex : « Ajouter un mot de passe
  CryptPad pour plus de sécurité ou laisser vide et continuer ». Laisser vide garde le compte
  comme avant.
- Les utilisateurs qui ont déjà un compte, ou qui ont laissé le champ vide, le définissent plus
  tard dans les **Préférences** de CryptPad, **Sécurité et confidentialité**,
  **Changer de mot de passe**, en laissant « Mot de passe actuel » vide.

Dès lors, CryptPad le demande après Dex, et le serveur ne peut plus reconstruire les clés du
compte.

- Un mot de passe CryptPad perdu fait perdre les documents. Personne ne peut le réinitialiser,
  et la réinitialisation du mot de passe de l'annuaire n'y change rien.
- Le mot de passe est facultatif et propre à chaque utilisateur. Les comptes qui n'en
  définissent pas continuent de fonctionner comme avant.
- La désactivation de l'option ne supprime pas les mots de passe déjà définis. Ces utilisateurs
  continuent à le saisir, et ne peuvent plus le changer.
- Les utilisateurs qui ont un mot de passe CryptPad peuvent aussi activer la double
  authentification CryptPad.

### Comptes invités

Avec **Comptes invités** activé, la page de connexion de CryptPad affiche le formulaire nom
d'utilisateur et mot de passe à côté du bouton du domaine utilisateur. L'inscription reste
fermée : seuls les liens d'invitation créent des comptes.

1. Un administrateur CryptPad ouvre **Administration**, **Registre utilisateur·ices**.
2. Il saisit un nom et clique sur **Créer un lien d'invitation**.
3. Il envoie le lien par le moyen de son choix. CryptPad n'envoie pas d'emails.

Chaque lien crée un seul compte. La personne invitée choisit un nom d'utilisateur et un mot de
passe. Un mot de passe perdu fait perdre les documents. Elle protège son compte avec la double
authentification CryptPad dans **Préférences**, **Sécurité et confidentialité**.

La désactivation de l'option masque le formulaire. Les comptes invités conservent leurs données
et peuvent toujours se connecter depuis `https://<host>/login/#standard-login`.

### Double authentification de CryptPad

CryptPad a sa propre authentification à deux facteurs, qui demande le mot de passe CryptPad.
Quand **Mot de passe CryptPad** est désactivé, les comptes du domaine utilisateur n'en ont pas :
le bloc leur est donc masqué. Quand l'option est activée, CryptPad affiche le bloc à tous les
comptes : les utilisateurs du domaine utilisateur doivent définir leur mot de passe CryptPad
avant d'activer la double authentification, sinon elle répond « Nom d'utilisateur·ice ou mot de
passe invalide ».

Un utilisateur du domaine utilisateur avec un mot de passe CryptPad peut activer à la fois le
code à usage unique de Dex et la double authentification CryptPad. Il saisit alors deux codes :
celui de Dex sur la page de connexion, puis celui de CryptPad après son mot de passe CryptPad. Son
application affiche deux entrées.

Quand un utilisateur perd son application, CryptPad permet de désactiver la double
authentification de deux façons, testées sur CryptPad 2026.10 :

1. Avec le code de récupération que CryptPad a affiché une seule fois à la configuration :
   l'utilisateur ouvre `https://<host>/recovery/`, saisit son nom d'utilisateur et son mot de
   passe, colle le code de récupération et clique sur **Désactiver 2FA**. Il arrive sur son
   drive.
2. Sans ce code : sur la même page, l'utilisateur clique sur
   **Code de récupération oublié**. CryptPad affiche un texte signé qui commence par
   `"intent": "Disable TOTP"`. L'utilisateur l'envoie à un administrateur CryptPad, qui ouvre
   **Administration**, **Base de données**, le colle dans **Récupération 2FA** et clique sur
   **Désactiver 2FA pour ce compte**. Le rapport doit indiquer « Succès de la vérification de
   la signature: true ». Cliquez ensuite sur **Désactiver**, puis **Êtes-vous sûr·e ?** dans
   les 3 secondes, sinon le bouton revient et rien ne se passe. CryptPad affiche **Succès**.

`reset-otp` ne touche à rien de tout cela : il n'efface que le code à usage unique de Dex.

Le panneau d'administration de CryptPad peut l'imposer à tous les comptes. Cela bloquerait les
comptes du domaine utilisateur sans mot de passe CryptPad, administrateurs compris. Le module
masque cet interrupteur. S'il a quand même été activé, le module l'annule au démarrage suivant
de CryptPad : redémarrez le module depuis la page État.

## Administrateurs CryptPad

Le panneau d'administration de CryptPad définit la limite de stockage, ferme le bouton de
financement participatif, lit les statistiques de l'instance et traite les tickets de support.
On y accède depuis le menu du compte.

Un utilisateur l'obtient quand sa clé publique de signature figure dans les Paramètres du
module :

1. L'utilisateur se connecte une fois. La clé n'existe qu'après la première connexion.
2. L'utilisateur ouvre les **Préférences** dans CryptPad et copie la clé publique de signature.
3. Vous la collez dans **Clés publiques des administrateurs** dans les Paramètres du module, une
   clé par ligne.

La forme complète `[user@host/key=]` et la clé seule de 44 caractères sont toutes deux
acceptées.

La limite de stockage est de 50 MB par compte par défaut. Modifiez-la dans le panneau
d'administration de CryptPad, pour tout le monde ou pour un compte. CryptPad la conserve dans
ses propres données, qui sont dans la sauvegarde.

## Sauvegarde, restauration, clonage et déplacement

La sauvegarde du module contient les documents, les fichiers, les comptes et leurs graines de
clés, et le secret OIDC. Sans le volume `data`, personne ne peut rouvrir ses documents.

### Restauration

Let's Encrypt est désactivé à la restauration : le DNS ne pointe peut-être pas encore vers le
nouveau nœud. Réactivez-le dans Paramètres une fois que les deux noms résolvent vers le nœud.

Une restauration à côté d'une source en fonctionnement donne deux instances avec les mêmes noms
d'hôte (voir ci-dessous).

### Clonage et déplacement

Un clonage ou un déplacement produit une copie identique : mêmes noms d'hôte, mêmes paramètres,
mêmes documents, et elle démarre. Seul Let's Encrypt est désactivé. Réactivez-le dans
Paramètres une fois que les deux noms résolvent vers le nœud.

Tant qu'un clone et sa source s'exécutent sur le même nœud avec les mêmes noms d'hôte, Traefik a
deux routes pour chaque nom. Donnez à l'un des deux de nouveaux noms d'hôte dans Paramètres, ou
supprimez-le.

### Domaine utilisateur absent du cluster

Une copie conserve un domaine utilisateur qui n'est pas dans le cluster, et démarre. Personne ne
peut se connecter tant que le domaine n'est pas revenu. Le module le lie alors à nouveau et la
connexion fonctionne, sans rien à enregistrer.

## Désinstallation

```sh
remove-module --no-preserve cryptpad1
```

Cette commande supprime les documents. Faites d'abord une sauvegarde si vous risquez d'en avoir
besoin.

## Dépannage

**Le cadre de l'éditeur affiche « this page may be temporarily unavailable » (cette page est
peut-être temporairement indisponible).** L'hôte du bac à sable n'a pas de certificat de
confiance. Vérifiez que Let's Encrypt est affiché activé dans Paramètres. S'il est affiché
désactivé, la demande a échoué pour l'un des noms : consultez l'erreur de la tâche, corrigez le
DNS, et enregistrez une fois.

**Dex affiche « Internal Server Error » après le mot de passe.** Lisez le journal de Dex :

```sh
runagent -m cryptpad1 podman logs --since 15m dex-app
```

`missing following required attribute(s): ["displayName"]` signifie que le compte n'a pas de
nom affiché. Définissez-en un dans le domaine utilisateur, ou utilisez un autre compte.
`Invalid credentials` indique un mot de passe erroné.

**Personne ne peut se connecter.** Vérifiez le groupe d'accès dans Paramètres. Un groupe qui
n'existe pas ne laisse entrer personne. Un domaine utilisateur supprimé bloque aussi toute
connexion : rétablissez-le, ou choisissez-en un nouveau dans Paramètres.

**Let's Encrypt échoue avec `NXDOMAIN` alors que l'enregistrement existe.** Les résolveurs
publics ont encore l'ancienne réponse en cache. Attendez 30 minutes après le dernier
enregistrement échoué, puis enregistrez une fois.

**Un utilisateur obtient « Nom d'utilisateur·ice ou mot de passe invalide » en activant la
double authentification dans CryptPad.** Ce bloc demande le mot de passe CryptPad. Les comptes
du domaine utilisateur n'en ont pas, sauf si **Mot de passe CryptPad** est activé et qu'ils en
ont défini un. Utilisez plutôt le code à usage unique, ou laissez-les définir d'abord un mot de
passe CryptPad. Le bloc leur est masqué quand **Mot de passe CryptPad** est désactivé, et
affiché quand il est activé.

**Un utilisateur a perdu son application d'authentification.** Pour le code à usage unique du
domaine utilisateur, utilisez **Réinitialiser un code à usage unique** sur la page Sécurité.
Pour la double authentification CryptPad, voir
[Double authentification de CryptPad](#double-authentification-de-cryptpad) : l'utilisateur va
sur `/recovery/`, avec son code de récupération ou avec le texte qu'un administrateur colle
dans **Administration**, **Base de données**, **Récupération 2FA**.

**Le bouton Désactiver de la récupération 2FA ne fait rien.** Il demande **Êtes-vous sûr·e ?**
pendant 3 secondes seulement. Cliquez de nouveau dessus dans ce délai.

**Tout le monde doit configurer la double authentification et personne ne peut aller plus
loin.** La double authentification a été imposée à tous les comptes depuis le panneau
d'administration de CryptPad. Redémarrez le module depuis la page État : le module l'annule au
démarrage.

**`reset-otp` répond « This user never signed in to CryptPad ».** Dex ne connaît l'utilisateur
qu'après une première connexion, et le nom doit être l'identifiant de connexion (`uid` ou
`sAMAccountName`), avec la même casse. Il n'y a rien à réinitialiser.

**Un utilisateur a oublié son mot de passe CryptPad, ou une personne invitée a oublié le
sien.** Personne ne peut récupérer les documents. Les documents qu'elle a partagés avec
d'autres restent disponibles pour ces personnes, qui peuvent les partager à nouveau avec un
nouveau compte.
