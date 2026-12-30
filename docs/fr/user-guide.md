# Guide de l'utilisateur

[English](../user-guide.md) · **Français** · [Español](../es/user-guide.md) · [Italiano](../it/user-guide.md) · [Deutsch](../de/user-guide.md)

Ce guide s'adresse aux personnes qui utilisent CryptPad. Votre administrateur vous donne son
adresse.

CryptPad est une suite bureautique dans le navigateur : documents, tableurs, présentations,
kanban, formulaires, sondages et tableau blanc. Plusieurs personnes peuvent modifier le même
document en même temps.

## Se connecter

Ouvrez l'adresse que votre administrateur vous a donnée et cliquez sur **Connexion**. Vous
arrivez sur la page de connexion de votre entreprise. Utilisez votre compte d'entreprise et
votre mot de passe habituels.

CryptPad n'a pas de mot de passe propre. Quand votre mot de passe change, rien ne change dans
CryptPad : vos documents restent où ils sont.

Si vous obtenez « Login error » (erreur de connexion) après le mot de passe, votre compte n'est
peut-être pas autorisé. Demandez à votre administrateur.

### Code à usage unique

Votre administrateur peut demander un code à usage unique après votre mot de passe. La première
fois, la page affiche un code QR. Scannez-le avec une application d'authentification sur votre
téléphone (Aegis, FreeOTP, Google Authenticator...) et saisissez le code à 6 chiffres qu'elle
affiche. Saisissez ensuite un nouveau code à chaque connexion.

Si vous perdez votre téléphone, demandez à votre administrateur de réinitialiser votre code.
Vous scannerez un nouveau code QR.

### Mot de passe CryptPad

Votre administrateur peut vous permettre d'ajouter un mot de passe CryptPad. Sans lui, le
serveur conserve les clés de votre compte : l'exploitant du serveur pourrait donc techniquement
lire vos documents. Avec lui, vous seul le pouvez.

À votre première connexion, CryptPad vous le propose tout de suite : saisissez-le deux fois, ou
laissez vide et continuez. Pour l'ajouter plus tard, ouvrez **Préférences**, **Sécurité et
confidentialité**, **Changer de mot de passe**. Laissez « Mot de passe actuel » vide et
saisissez le nouveau mot de passe deux fois. Dès lors, CryptPad le demande après la page de
connexion de votre entreprise.

Gardez-le en lieu sûr. Personne ne peut le réinitialiser. Si vous le perdez, vous perdez vos
documents. Vous pouvez alors aussi activer la double authentification de CryptPad sur la même
page. Si votre administrateur demande aussi un code à usage unique sur la page de connexion,
vous avez alors deux entrées dans votre application et saisissez deux codes : un sur la page de
connexion, un après votre mot de passe CryptPad.

### Double authentification de CryptPad

Dans **Préférences**, **Sécurité et confidentialité**, saisissez votre mot de passe CryptPad et
cliquez sur **Commencer la configuration 2FA**. CryptPad affiche un code de récupération
**une seule fois** : conservez-le en lieu sûr, ailleurs que sur votre téléphone. Scannez
ensuite le code QR et saisissez un code pour confirmer.

Si vous perdez votre téléphone :

1. Ouvrez `/recovery/` à l'adresse de CryptPad, saisissez votre nom d'utilisateur et votre mot
   de passe.
2. Collez votre code de récupération et cliquez sur **Désactiver 2FA**. Vous retrouvez l'accès,
   sans double authentification.
3. Sans le code de récupération, cliquez sur **Code de récupération oublié**, copiez le texte
   que CryptPad affiche et envoyez-le à votre administrateur. Il désactive la double
   authentification pour vous.

### Comptes invités

Si vous ne faites pas partie de l'entreprise, un administrateur peut vous envoyer un lien
d'invitation. Ouvrez-le, choisissez un nom d'utilisateur et un mot de passe, et connectez-vous
ensuite avec le formulaire de la page **Connexion**. Les mêmes règles s'appliquent : un mot de
passe perdu fait perdre vos documents.

## Votre drive

Une fois connecté, **CryptDrive** contient vos documents et fichiers. Créez un document avec
**Nouveau**. Organisez-les dans des dossiers. Chaque compte a une limite de stockage, affichée
en bas à gauche.

## Partager un document

Cliquez sur **Partager** dans un document. Vous pouvez le partager avec :

- un contact ou une équipe dans CryptPad, qui le trouve alors dans son drive.
- un lien. Toute personne qui a le lien peut ouvrir le document, avec les droits que vous avez
  choisis : lecture seule ou édition.

Le lien contient la clé du document. Envoyez-le uniquement aux personnes qui doivent le lire.
Selon les réglages du serveur, les personnes sans compte ne pourront peut-être pas l'ouvrir.
Demandez à votre administrateur.

## Sans compte

Vous pouvez peut-être ouvrir CryptPad sans vous connecter, si votre administrateur l'autorise.
Vos documents sont alors conservés uniquement dans ce navigateur. Si vous effacez les données
du navigateur ou changez d'ordinateur, vous les perdez. Un document qu'aucun compte ne conserve
est supprimé après 90 jours sans activité.

Connectez-vous pour conserver vos documents durablement. Quand CryptPad propose de stocker le
document dans votre CryptDrive, cliquez sur **Stocker**.

## Confidentialité

Les documents sont chiffrés dans votre navigateur avant d'atteindre le serveur. Le serveur
conserve aussi une clé pour votre compte, afin qu'une réinitialisation de mot de passe ne fasse
pas perdre vos documents. Cela signifie que l'exploitant du serveur peut techniquement les
lire. N'y stockez rien que votre entreprise ne doit pas voir.
