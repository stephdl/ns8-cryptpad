# Guía del administrador

[English](../admin-guide.md) · [Français](../fr/admin-guide.md) · **Español** · [Italiano](../it/admin-guide.md) · [Deutsch](../de/admin-guide.md)

Esta guía es para el administrador de NS8 que instala y gestiona CryptPad.

## Instalación

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

El módulo necesita un dominio de usuarios en el clúster, OpenLDAP o Samba. Cree uno primero en
**Dominios y usuarios**.

### Disco adicional

Los documentos pueden estar en un disco adicional del nodo. Cuando el nodo tiene uno, el
cuadro de diálogo de instalación permite elegir un disco para tres volúmenes:

| Volumen | Contenido |
| --- | --- |
| `datastore` | Los documentos cifrados. Contiene la mayor parte de los datos. |
| `blob` | Los archivos subidos. |
| `data` | Las semillas de claves de las cuentas, los pins, los decretos y el archivo de documentos eliminados. |

Sin `data`, nadie puede volver a abrir sus documentos. Póngalo en un disco tan fiable como los
demás. Los demás volúmenes se quedan en el disco predeterminado porque son pequeños.

Desde la línea de comandos, indique el punto de montaje del disco para cada volumen:

```sh
api-cli run cluster/add-module --data '{"image":"ghcr.io/stephdl/cryptpad:latest","node":1,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

La elección se hace cuando se crea la instancia. Una instancia instalada antes de esta opción
mantiene `data` en el disco predeterminado. Para pasar una instancia a otro disco, trasládela
en el Centro de Software y elija el disco: el núcleo copia los volúmenes con rsync. Desde la
línea de comandos, un traslado es una clonación que sustituye al origen:

```sh
api-cli run cluster/clone-module --data '{"module":"cryptpad1","node":1,"replace":true,"volumes":{"datastore":"/srv/pool0","blob":"/srv/pool0","data":"/srv/pool0"}}'
```

## Antes de la primera configuración

CryptPad necesita dos nombres de host, ambos apuntando al nodo:

- el host principal, por ejemplo `cryptpad.example.org`. Es el que abren los usuarios.
- el host sandbox, por ejemplo `cryptpad-sandbox.example.org`. CryptPad carga desde él los
  editores en marcos aislados. Los usuarios nunca lo escriben.

Los dos nombres deben ser distintos. Un subdominio basta. CryptPad se niega a funcionar sin un
sandbox separado: un editor que sea vulnerado no debe alcanzar las claves de la página
principal.

Cree los dos registros DNS antes de guardar con Let's Encrypt, y espere a que responda un
resolutor público:

```sh
dig +short cryptpad-sandbox.example.org @8.8.8.8
```

Si guarda antes de que exista el registro, los resolutores públicos guardan en caché la
respuesta `NXDOMAIN` durante un máximo de 30 minutos. Let's Encrypt además bloquea el nombre
durante una hora después de 5 solicitudes fallidas. Cuando eso ocurra, espere, o elija un
nombre de host nuevo que nadie haya consultado todavía.

## Configuración

| Campo | Significado |
| --- | --- |
| Nombre de host principal | Donde los usuarios abren CryptPad. Dex se sirve en `https://<host>/dex`. |
| Nombre de host sandbox | Segundo nombre de host, debe ser distinto del principal. |
| Let's Encrypt | Solicitar un certificado para los dos nombres. El interruptor solo aparece activado cuando existen los dos certificados. |
| Dominio de usuarios | El dominio de usuarios de NS8 que se usa para iniciar sesión. Obligatorio. |
| Grupo de acceso | Opcional. Solo los miembros de este grupo pueden iniciar sesión. Vacío deja entrar a todos los usuarios del dominio. |
| Editores de oficina | Descargar los editores Euro-Office. Con esto se aceptan las licencias de Euro-Office y ONLYOFFICE. |
| Claves públicas de los administradores | Cuentas de CryptPad que obtienen el panel de administración, una clave por línea. |
| Acceso de invitados | Las personas que no han iniciado sesión pueden abrir documentos compartidos. Consulte [Invitados](#invitados). |
| Los invitados pueden crear documentos | Las personas que no han iniciado sesión pueden crear documentos. |

Los navegadores necesitan un certificado de confianza en los dos nombres. CryptPad abre su
websocket desde un shared worker, y ahí Chrome no aplica una excepción de certificado: con un
certificado autofirmado, el drive se queda en "Cargar el disco". Sin Let's Encrypt, suba un
certificado de confianza en **Certificados TLS**.

Los editores de oficina se descargan en el siguiente arranque y se conservan en el volumen
`office-dist`. Esto ocupa varios cientos de MB y tarda unos minutos.

El grupo de acceso se vuelve a leer cada 15 minutos, y cuando cambia el dominio de usuarios. Si
no se puede leer el grupo, se conservan los últimos miembros conocidos. Si el grupo no existe,
nadie puede iniciar sesión.

Cada vez que se guarda, CryptPad se reinicia. Las personas conectadas en ese momento ven cómo
se reconecta.

## Invitados

De forma predeterminada, cualquiera que pueda llegar al host principal puede crear documentos
sin iniciar sesión. CryptPad los almacena en el servidor, cifrados, y guarda la clave en el
enlace y en el navegador. Un documento que no guarda ninguna cuenta se elimina tras 90 días sin
actividad.

Dos opciones en **Autenticación** limitan esto:

- **Los invitados pueden crear documentos** desactivada: las personas que no han iniciado
  sesión no pueden crear documentos ni guardarlos en el drive de su navegador. Siguen pudiendo
  abrir y editar los documentos compartidos con ellas.
- **Acceso de invitados** desactivada: cada aplicación pide iniciar sesión, incluso desde un
  enlace compartido. Los documentos ya no se pueden compartir con personas ajenas al dominio de
  usuarios. Esto abarca también la primera opción.

CryptPad aplica las dos opciones en el navegador. Ocultan las funciones en el uso normal. Un
cliente modificado puede seguir guardando datos en el servidor. Los usuarios deben recargar
CryptPad para ver el cambio.

El panel de administración de CryptPad no tiene estas opciones. El módulo las escribe en
`/cryptpad/customize/application_config.js`.

## Seguridad de las cuentas

La página **Seguridad** del módulo contiene estas opciones. Cada bloque tiene su propio botón
**Guardar**, y al guardar se conservan los campos de la página Configuración tal como están.

Los usuarios del dominio de usuarios inician sesión a través de Dex con su contraseña del
directorio. El atributo de correo no es necesario: Dex construye una dirección a partir del
nombre para mostrar y el dominio.

De forma predeterminada, el servidor guarda una semilla de claves por cada cuenta. Restablecer
la contraseña en el directorio conserva los documentos, pero el operador del servidor puede
técnicamente leerlos. Las opciones siguientes cambian esto.

### Código de un solo uso

Con **Pedir un código de un solo uso** activada, Dex pide un código de una aplicación de
autenticación (Aegis, FreeOTP, Google Authenticator...) después de la contraseña del
directorio. En el siguiente inicio de sesión, cada usuario escanea un código QR e introduce un
primer código. La aplicación muestra la entrada como `CryptPad <host>`.

Cuando un usuario pierde la aplicación, introduzca su nombre de inicio de sesión en
**Restablecer un código de un solo uso** en la página Seguridad, o ejecute el comando
siguiente. Esto solo restablece el código de un solo uso de Dex. No afecta a la autenticación
de dos factores de CryptPad de las cuentas invitadas:

```sh
api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'
```

El usuario escanea un código QR nuevo en el siguiente inicio de sesión. Desactivar la opción y
volver a activarla conserva los códigos ya configurados.

### Contraseña de CryptPad

Con **Contraseña de CryptPad** activada, cada usuario del dominio de usuarios puede añadir una
contraseña de CryptPad:

- En su primer inicio de sesión, CryptPad la ofrece justo después de Dex: "Add a CryptPad
  password for extra security or leave empty and continue" (añada una contraseña de CryptPad
  para más seguridad, o déjela vacía y continúe). Si la deja vacía, la cuenta queda como antes.
- Los usuarios que ya tienen una cuenta, o la dejaron vacía, la definen más tarde en las
  **Preferencias** de CryptPad, **Seguridad y privacidad**, **Cambiar tu contraseña**, dejando
  "Contraseña actual" vacía.

A partir de entonces, CryptPad la pide después de Dex, y el servidor ya no puede reconstruir
las claves de la cuenta.

- Perder la contraseña de CryptPad hace perder los documentos. Nadie puede restablecerla, y
  restablecer la contraseña del directorio no ayuda.
- La contraseña es opcional y propia de cada usuario. Las cuentas que no definen ninguna siguen
  funcionando como antes.
- Desactivar la opción no quita las contraseñas ya definidas. Esos usuarios siguen
  introduciéndola, y ya no pueden cambiarla.
- Los usuarios con una contraseña de CryptPad también pueden activar la autenticación de dos
  factores de CryptPad.

### Cuentas invitadas

Con **Cuentas invitadas** activada, la página de inicio de sesión de CryptPad muestra el
formulario de nombre de usuario y contraseña junto al botón del dominio de usuarios. El
registro sigue cerrado: solo los enlaces de invitación crean cuentas.

1. Un administrador de CryptPad abre **Administración**, **User directory** (directorio de
   usuarios).
2. Rellena un nombre y hace clic en **Create invitation link** (crear enlace de invitación).
3. Envía el enlace por cualquier canal. CryptPad no envía correos.

Cada enlace crea una sola cuenta. La persona invitada elige un nombre de usuario y una
contraseña. Perder la contraseña hace perder los documentos. La persona protege su cuenta con
la autenticación de dos factores de CryptPad en **Preferencias**,
**Seguridad y privacidad**.

Desactivar la opción oculta el formulario. Las cuentas invitadas conservan sus datos y todavía
pueden iniciar sesión desde `https://<host>/login/#standard-login`.

### Autenticación de dos factores de CryptPad

CryptPad tiene su propia autenticación de dos factores, que pide la contraseña de CryptPad.
Mientras **Contraseña de CryptPad** está desactivada, las cuentas del dominio de usuarios no
tienen ninguna, así que el bloque está oculto para ellas. Mientras está activada, CryptPad
muestra el bloque a todas las cuentas: los usuarios del dominio de usuarios deben definir su
contraseña de CryptPad antes de activar la autenticación de dos factores, o responde "Nombre de
usuario o contraseña no válidos".

Un usuario del dominio de usuarios con una contraseña de CryptPad puede activar tanto el código
de un solo uso de Dex como los dos factores de CryptPad. Entonces introduce dos códigos: el de
Dex en la página de inicio de sesión y el de CryptPad después de su contraseña de CryptPad. Su
aplicación muestra dos entradas.

Cuando un usuario pierde su aplicación, CryptPad permite desactivar la autenticación de dos
factores de dos maneras, probadas en CryptPad 2026.10:

1. Con el código de recuperación que CryptPad mostró una sola vez al configurarla: el usuario
   abre `https://<host>/recovery/`, introduce su nombre de usuario y contraseña, pega el código
   de recuperación y hace clic en **Disable 2FA** (desactivar los dos factores). Llega a su
   drive.
2. Sin él: en la misma página, el usuario hace clic en **Forgot recovery code** (he olvidado el
   código de recuperación). CryptPad muestra un texto firmado que empieza por
   `"intent": "Disable TOTP"`. El usuario lo envía a un administrador de CryptPad, que abre
   **Administración**, **Base de datos**, lo pega en **2FA Recovery** (recuperación de los dos
   factores) y hace clic en **Disable 2FA for this account** (desactivar para esta cuenta). El
   informe debe decir "Signature verification success: true". Después, haga clic en **Disable**
   (Desactivar), y en **¿Estás seguro/a?** en menos de 3 segundos, o el botón vuelve a su
   estado anterior y no ocurre nada. CryptPad muestra **Éxito**.

`reset-otp` no toca nada de esto: solo borra el código de un solo uso de Dex.

El panel de administración de CryptPad puede imponer esta autenticación a todas las cuentas. Eso dejaría fuera a
las cuentas del dominio de usuarios sin contraseña de CryptPad, administradores incluidos. El
módulo oculta este interruptor. Si se activó de todos modos, el módulo lo anula en el siguiente
arranque de CryptPad: reinicie el módulo desde la página Estado.

## Administradores de CryptPad

El panel de administración de CryptPad define el límite de almacenamiento, cierra el botón de
financiación colectiva, lee las estadísticas de la instancia y gestiona las solicitudes de
soporte. Se accede desde el menú de la cuenta.

Un usuario obtiene ese panel cuando su clave pública de firma está en la Configuración del módulo:

1. El usuario inicia sesión una vez. La clave solo existe después del primer inicio de sesión.
2. El usuario abre las **Preferencias** en CryptPad y copia la clave pública de firma.
3. Usted la pega en **Claves públicas de los administradores** en la Configuración del módulo,
   una clave por línea.

Se aceptan tanto la forma completa `[user@host/key=]` como la clave de 44 caracteres sola.

El límite de almacenamiento es de 50 MB por cuenta de forma predeterminada. Cámbielo en el
panel de administración de CryptPad, para todos o para una cuenta. CryptPad lo guarda en sus
propios datos, que están en la copia de seguridad.

## Copia de seguridad, restauración, clonación y traslado

La copia de seguridad del módulo contiene los documentos, los archivos, las cuentas y sus
semillas de claves, y el secreto OIDC. Sin el volumen `data`, nadie puede volver a abrir sus
documentos.

### Restauración

Let's Encrypt se desactiva al restaurar: puede que el DNS todavía no apunte al nuevo nodo.
Vuelva a activarlo en Configuración cuando los dos nombres se resuelvan al nodo.

Una restauración junto a un origen en funcionamiento da dos instancias con los mismos nombres
de host, véase más abajo.

### Clonación y traslado

Una clonación o un traslado es una copia idéntica: los mismos nombres de host, la misma
configuración, los mismos documentos, y arranca. Solo se desactiva Let's Encrypt. Vuelva a
activarlo en Configuración cuando los dos nombres se resuelvan al nodo.

Mientras una clonación y su origen se ejecutan en el mismo nodo con los mismos nombres de host,
Traefik tiene dos rutas para cada nombre. Dé a una de ellas nombres de host nuevos en
Configuración, o elimínela.

### Dominio de usuarios que no está en el clúster

Una copia conserva un dominio de usuarios que no está en el clúster, y arranca. Nadie puede
iniciar sesión hasta que el dominio vuelva. Entonces el módulo lo vincula de nuevo y el inicio
de sesión funciona, sin nada que guardar.

## Desinstalación

```sh
remove-module --no-preserve cryptpad1
```

Esto elimina los documentos. Haga antes una copia de seguridad si puede necesitarlos.

## Resolución de problemas

**El marco del editor muestra "this page may be temporarily unavailable" (puede que esta página
no esté disponible temporalmente).** El host sandbox no tiene un certificado de confianza.
Compruebe que Let's Encrypt aparece activado en Configuración. Si aparece desactivado, la
solicitud falló para uno de los nombres: mire el error de la tarea, corrija el DNS y guarde una
vez.

**Dex muestra "Internal Server Error" después de la contraseña.** Lea el registro de Dex:

```sh
runagent -m cryptpad1 podman logs --since 15m dex-app
```

`missing following required attribute(s): ["displayName"]` significa que la cuenta no tiene
nombre para mostrar. Defina uno en el dominio de usuarios, o use otra cuenta.
`Invalid credentials` es una contraseña incorrecta.

**Nadie puede iniciar sesión.** Compruebe el grupo de acceso en Configuración. Un grupo que no
existe no deja entrar a nadie. Un dominio de usuarios eliminado también bloquea todos los
inicios de sesión: vuelva a ponerlo, o elija uno nuevo en Configuración.

**Let's Encrypt falla con `NXDOMAIN` aunque el registro existe.** Los resolutores públicos
todavía tienen en caché la respuesta antigua. Espere 30 minutos después del último guardado
fallido y guarde una vez.

**Un usuario recibe "Nombre de usuario o contraseña no válidos" al activar la autenticación de
dos factores en CryptPad.** Ese bloque pide la contraseña de CryptPad. Las cuentas del dominio
de usuarios no tienen ninguna a menos que **Contraseña de CryptPad** esté activada y definan
una. Use en su lugar el código de un solo uso, o permítales definir primero una contraseña de
CryptPad. El bloque está oculto para ellas mientras **Contraseña de CryptPad** está
desactivada, y se muestra mientras está activada.

**Un usuario perdió su aplicación de autenticación.** Para el código de un solo uso del dominio
de usuarios, use **Restablecer un código de un solo uso** en la página Seguridad. Para la
autenticación de dos factores de CryptPad, consulte
[Autenticación de dos factores de CryptPad](#autenticación-de-dos-factores-de-cryptpad): el usuario va
a `/recovery/`, con su código de recuperación o con el texto que un administrador pega en
**Administración**, **Base de datos**, **2FA Recovery**.

**El botón Disable de 2FA Recovery no hace nada.** Pregunta **¿Estás seguro/a?** solo durante
3 segundos. Haga clic de nuevo dentro de ese tiempo.

**Se pide a todos que configuren la autenticación de dos factores y nadie puede pasar de ahí.**
La autenticación de dos factores se impuso a todas las cuentas desde el panel de
administración de CryptPad. Reinicie el módulo desde la página Estado: el módulo la anula al
arrancar.

**`reset-otp` responde "This user never signed in to CryptPad".** Dex solo conoce al usuario
después de un primer inicio de sesión, y el nombre debe ser el de inicio de sesión (`uid` o
`sAMAccountName`), con las mismas mayúsculas y minúsculas. No hay nada que restablecer.

**Un usuario olvidó su contraseña de CryptPad, o una persona invitada olvidó la suya.** Nadie
puede recuperar los documentos. Los documentos que compartió con otros siguen disponibles para
esas personas, que pueden volver a compartirlos con una cuenta nueva.
