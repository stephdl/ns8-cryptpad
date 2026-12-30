# User guide

**English** · [Français](fr/user-guide.md) · [Español](es/user-guide.md) · [Italiano](it/user-guide.md) · [Deutsch](de/user-guide.md)

This guide is for the people who use CryptPad. Your administrator gives you its address.

CryptPad is an office suite in the browser: documents, sheets, presentations, kanban, forms,
polls and whiteboard. Several people can edit the same document at the same time.

## Sign in

Open the address your administrator gave you and click **Log in**. You go to the sign-in page
of your company. Use your usual company account and password.

CryptPad has no password of its own. When your password changes, nothing changes in CryptPad:
your documents stay where they are.

If you get "Login error" after the password, your account may not be allowed. Ask your
administrator.

### One-time code

Your administrator can ask for a one-time code after your password. The first time, the page
shows a QR code. Scan it with an authenticator app on your phone (Aegis, FreeOTP, Google
Authenticator...) and enter the 6-digit code it shows. Then enter a new code at each sign-in.

If you lose your phone, ask your administrator to reset your code. You will scan a new QR code.

### CryptPad password

Your administrator can let you add a CryptPad password. Without it, the server keeps the keys
of your account, so the server operator could technically read your documents. With it, only
you can.

At your first sign-in, CryptPad offers it right away: type it twice, or leave it empty and
continue. To add it later, open **Settings**, **Security & Privacy**, **Change your password**.
Leave "Current password" empty and type the new password twice. From then on, CryptPad asks for
it after the sign-in page of your company.

Keep it safe. Nobody can reset it. If you lose it, you lose your documents. You can then also
turn on the CryptPad two-factor authentication on the same page. If your administrator also
asks for a one-time code at the sign-in page, you then have two entries in your app and enter
two codes: one at the sign-in page, one after your CryptPad password.

### CryptPad two-factor authentication

In **Settings**, **Security & Privacy**, enter your CryptPad password and click **Begin 2FA
setup**. CryptPad shows a recovery code **once**: save it somewhere safe, away from your phone.
Then scan the QR code and enter a code to confirm.

If you lose your phone:

1. Open `/recovery/` on the CryptPad address, enter your user name and password.
2. Paste your recovery code and click **Disable 2FA**. You are back in, without two-factor.
3. Without the recovery code, click **Forgot recovery code**, copy the text CryptPad shows and
   send it to your administrator. They turn two-factor off for you.

### Invited accounts

If you are not part of the company, an administrator may send you an invitation link. Open it,
pick a user name and a password, and sign in later with the form on the **Log in** page. The
same rules apply: a lost password loses your documents.

## Your drive

Once signed in, **CryptDrive** holds your documents and files. Create a document with
**New**. Organize them in folders. Each account has a storage limit, shown at the bottom left.

## Share a document

Click **Share** in a document. You can share it with:

- a contact or a team in CryptPad, who then finds it in their drive.
- a link. Anyone who has the link can open the document, with the rights you chose: view or
  edit.

The link holds the key of the document. Send it only to the people who should read it.
Depending on the server settings, people without an account may not be able to open it. Ask
your administrator.

## Without an account

You may be able to open CryptPad without signing in, if your administrator allows it. Your
documents are then kept only in this browser. If you clear the browser data or change
computer, you lose them. A document that no account keeps is deleted after 90 days without
activity.

Sign in to keep your documents for good. When CryptPad asks "store it in your CryptDrive",
click **Store**.

## Privacy

Documents are encrypted in your browser before they reach the server. The server also keeps a
key for your account, so that a password reset does not lose your documents. This means the
operator of the server can technically read them. Do not store anything there that your
company must not see.
