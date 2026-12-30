# Guía del usuario

[English](../user-guide.md) · [Français](../fr/user-guide.md) · **Español** · [Italiano](../it/user-guide.md) · [Deutsch](../de/user-guide.md)

Esta guía es para las personas que usan CryptPad. Su administrador le da la dirección.

CryptPad es una suite ofimática en el navegador: documentos, hojas de cálculo, presentaciones,
kanban, formularios, encuestas y pizarra. Varias personas pueden editar el mismo documento al
mismo tiempo.

## Iniciar sesión

Abra la dirección que le dio su administrador y haga clic en **Iniciar sesión**. Llegará a la
página de inicio de sesión de su empresa. Use su cuenta y contraseña habituales de la empresa.

CryptPad no tiene una contraseña propia. Cuando su contraseña cambia, nada cambia en CryptPad:
sus documentos siguen donde están.

Si aparece "Login error" (error de inicio de sesión) después de la contraseña, puede que su
cuenta no esté autorizada. Pregunte a su administrador.

### Código de un solo uso

Su administrador puede pedir un código de un solo uso después de la contraseña. La primera vez,
la página muestra un código QR. Escanéelo con una aplicación de autenticación en su teléfono
(Aegis, FreeOTP, Google Authenticator...) e introduzca el código de 6 dígitos que muestra.
Después, introduzca un código nuevo en cada inicio de sesión.

Si pierde el teléfono, pida a su administrador que restablezca su código. Escaneará un código
QR nuevo.

### Contraseña de CryptPad

Su administrador puede permitirle añadir una contraseña de CryptPad. Sin ella, el servidor
guarda las claves de su cuenta, así que el operador del servidor podría técnicamente leer sus
documentos. Con ella, solo usted puede hacerlo.

En su primer inicio de sesión, CryptPad la ofrece enseguida: escríbala dos veces, o déjela
vacía y continúe. Para añadirla más tarde, abra **Preferencias**, **Seguridad y privacidad**,
**Cambiar tu contraseña**. Deje "Contraseña actual" vacía y escriba la nueva contraseña dos
veces. A partir de entonces, CryptPad la pide después de la página de inicio de sesión de su
empresa.

Guárdela en un lugar seguro. Nadie puede restablecerla. Si la pierde, pierde sus documentos.
También puede entonces activar la autenticación de dos factores de CryptPad en la misma página.
Si su administrador además pide un código de un solo uso en la página de inicio de sesión,
tendrá dos entradas en su aplicación e introducirá dos códigos: uno en la página de inicio de
sesión y otro después de su contraseña de CryptPad.

### Autenticación de dos factores de CryptPad

En **Preferencias**, **Seguridad y privacidad**, introduzca su contraseña de CryptPad y haga
clic en **Begin 2FA setup** (iniciar la configuración de los dos factores). CryptPad muestra un
código de recuperación **una sola vez**: guárdelo en un lugar seguro, separado de su teléfono.
Después, escanee el código QR e introduzca un código para confirmar.

Si pierde el teléfono:

1. Abra `/recovery/` en la dirección de CryptPad, introduzca su nombre de usuario y
   contraseña.
2. Pegue su código de recuperación y haga clic en **Disable 2FA** (desactivar los dos
   factores). Vuelve a estar dentro, sin autenticación de dos factores.
3. Sin el código de recuperación, haga clic en **Forgot recovery code** (he olvidado el código
   de recuperación), copie el texto que muestra CryptPad y envíeselo a su administrador. Él
   desactiva la autenticación de dos factores por usted.

### Cuentas invitadas

Si no forma parte de la empresa, un administrador puede enviarle un enlace de invitación.
Ábralo, elija un nombre de usuario y una contraseña, e inicie sesión más adelante con el
formulario de la página **Iniciar sesión**. Se aplican las mismas reglas: perder la contraseña
hace perder sus documentos.

## Su drive

Una vez iniciada la sesión, **CryptDrive** contiene sus documentos y archivos. Cree un
documento con **Nuevo**. Organícelos en carpetas. Cada cuenta tiene un límite de
almacenamiento, que se muestra abajo a la izquierda.

## Compartir un documento

Haga clic en **Compartir** en un documento. Puede compartirlo con:

- un contacto o un equipo en CryptPad, que entonces lo encuentra en su drive.
- un enlace. Cualquiera que tenga el enlace puede abrir el documento, con los permisos que
  usted haya elegido: ver o editar.

El enlace contiene la clave del documento. Envíelo solo a las personas que deban leerlo. Según
la configuración del servidor, es posible que las personas sin cuenta no puedan abrirlo.
Pregunte a su administrador.

## Sin una cuenta

Puede que pueda abrir CryptPad sin iniciar sesión, si su administrador lo permite. Entonces sus
documentos se guardan solo en este navegador. Si borra los datos del navegador o cambia de
ordenador, los pierde. Un documento que no guarda ninguna cuenta se elimina tras 90 días sin
actividad.

Inicie sesión para conservar sus documentos definitivamente. Cuando CryptPad pregunte si quiere
guardar el documento en su CryptDrive ("¿Quieres guardarlo ahora?"), haga clic en **Guardar**.

## Privacidad

Los documentos se cifran en su navegador antes de llegar al servidor. El servidor también
guarda una clave de su cuenta, para que restablecer la contraseña no le haga perder sus
documentos. Esto significa que el operador del servidor puede técnicamente leerlos. No guarde
allí nada que su empresa no deba ver.
