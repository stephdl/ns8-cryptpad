# ns8-cryptpad

[English](README.md) · [Français](README.fr.md) · **Español** · [Italiano](README.it.md) · [Deutsch](README.de.md)

[CryptPad](https://cryptpad.org) para [NethServer 8](https://github.com/NethServer/ns8-core).
CryptPad es una suite ofimática colaborativa y cifrada: documentos, hojas de cálculo,
presentaciones, kanban, formularios, pizarra. Los editores Euro-Office, opcionales, abren
archivos de Word, Excel y PowerPoint.

Los usuarios inician sesión con su cuenta del dominio de usuarios de NS8. Cuando un
administrador restablece una contraseña en el dominio de usuarios, el usuario conserva todos
sus documentos. Unas opciones añaden un código de un solo uso, una contraseña de CryptPad, o
cuentas por invitación para personas ajenas al dominio de usuarios: consulte
[Seguridad de las cuentas](#seguridad-de-las-cuentas).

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

CryptPad necesita dos nombres de host que apunten al nodo. El principal sirve la aplicación y
el material de claves. El sandbox sirve los editores en marcos aislados.

## Documentación

- [Guía del administrador](docs/es/admin-guide.md): instalación, configuración, invitados,
  seguridad de las cuentas, administradores de CryptPad, copia de seguridad y restauración,
  resolución de problemas.
- [Guía del usuario](docs/es/user-guide.md): para las personas que usan CryptPad. Iniciar sesión,
  compartir, qué ocurre sin una cuenta.
- [Arquitectura](docs/es/architecture.md): flujo de inicio de sesión, semillas de claves,
  contenedores, unidades, acciones.

## Inicio rápido

```sh
add-module ghcr.io/stephdl/cryptpad:latest 1
```

Los documentos pueden ir en un disco adicional del nodo, que se elige en la instalación:
consulte la [Guía del administrador](docs/es/admin-guide.md#disco-adicional).

El comando muestra el nombre de la instancia, por ejemplo `cryptpad1`. Cree primero un registro
DNS para los dos nombres de host y después rellene la página Configuración, o bien:

```sh
api-cli run module/cryptpad1/configure-module --data '{"host": "cryptpad.example.org", "sandbox_host": "cryptpad-sandbox.example.org", "lets_encrypt": true, "user_domain": "example.org", "access_group": "", "office": false, "guest_creation": true, "guest_access": true}'
```

Cree los registros DNS antes de guardar por primera vez con Let's Encrypt. Los resolutores
públicos guardan en caché una consulta fallida como `NXDOMAIN` durante un máximo de 30 minutos.
Let's Encrypt además bloquea un nombre de host durante una hora después de 5 solicitudes
fallidas.

El servidor guarda una semilla de claves por cada cuenta, así que restablecer la contraseña
conserva los documentos. La contrapartida: el operador del servidor puede técnicamente leer los
documentos. Los datos se cifran en reposo, pero no hay cifrado de extremo a extremo frente al
operador del servidor. Informe a sus usuarios, o active **Contraseña de CryptPad** para que
puedan añadir una.

## Seguridad de las cuentas

Tres opciones en la página **Seguridad** del módulo. Están desactivadas de forma predeterminada
y funcionan juntas. En `configure-module` son los booleanos opcionales `otp`,
`cryptpad_password` y `local_accounts`.

| Opción | Qué hace | Si se pierde la contraseña o el teléfono |
| --- | --- | --- |
| Código de un solo uso | Dex pide un código de una aplicación de autenticación después de la contraseña del directorio. El código QR aparece en el siguiente inicio de sesión. | Restablezca el código en la página **Seguridad**. Los documentos se conservan. |
| Contraseña de CryptPad | Los usuarios del dominio de usuarios pueden añadir una contraseña de CryptPad: a los usuarios nuevos se les ofrece en su primer inicio de sesión, los usuarios existentes la definen en las **Preferencias** de CryptPad, **Seguridad y privacidad**, dejando "Contraseña actual" vacía. A partir de entonces el servidor ya no puede leer sus documentos. | Perder la contraseña de CryptPad hace perder los documentos. Nadie puede restablecerla. |
| Cuentas invitadas | Un administrador de CryptPad crea enlaces de invitación de un solo uso en **Administración**, **User directory** (directorio de usuarios), para personas ajenas al dominio de usuarios. El registro abierto sigue cerrado. | Perder la contraseña hace perder los documentos. |

Hay dos tipos de autenticación de dos factores, con dos códigos en la aplicación de
autenticación:

- **Código de un solo uso de Dex**: lo pide la página de inicio de sesión, para las cuentas del
  dominio de usuarios. El restablecimiento en la página **Seguridad**, o
  `api-cli run module/cryptpad1/reset-otp --data '{"user": "alice"}'`, solo borra este.
- **Dos factores de CryptPad**: lo activa cada usuario en las **Preferencias** de CryptPad,
  **Seguridad y privacidad**. Pide la contraseña de CryptPad, así que conviene a las cuentas
  invitadas. Con **Contraseña de CryptPad** desactivada, está oculto para las cuentas del
  dominio de usuarios. Con ella activada, lo ven, pero primero deben definir su contraseña de
  CryptPad, o responde "Nombre de usuario o contraseña no válidos".

Un usuario del dominio de usuarios que tiene una contraseña de CryptPad puede activar los dos:
entonces introduce el código de Dex en la página de inicio de sesión y el código de CryptPad
después de su contraseña de CryptPad. El código de Dex solo suele bastar.

Para quitar la autenticación de dos factores de CryptPad a un usuario que perdió su
aplicación:

1. El usuario abre `https://<host>/recovery/`, introduce su nombre de usuario y contraseña, y
   después el código de recuperación que CryptPad mostró una sola vez al activar la
   autenticación de dos factores.
2. Sin el código de recuperación, hace clic en **Forgot recovery code** (he olvidado el código
   de recuperación) en la misma página y envía el texto que muestra a un administrador de
   CryptPad.
3. El administrador abre **Administración**, **Base de datos**, pega ese texto en
   **2FA Recovery** (recuperación de la autenticación de dos factores), hace clic en
   **Disable 2FA for this account** (desactivar para esta cuenta), y después en **Disable**
   (Desactivar) y **¿Estás seguro/a?** en menos de 3 segundos.

El interruptor de administración de CryptPad que impone los dos factores a todos está oculto:
dejaría fuera a las cuentas sin contraseña de CryptPad, administradores incluidos. Si se activó
de todos modos, reinicie el módulo desde la página Estado para anularlo.

Desactivar **Contraseña de CryptPad** no quita las contraseñas ya definidas. Desactivar
**Cuentas invitadas** oculta el formulario, pero las personas invitadas todavía pueden iniciar
sesión desde `https://<host>/login/#standard-login`.

El campo de correo del dominio de usuarios no es necesario. Dex construye una dirección a
partir del nombre para mostrar y el dominio. CryptPad no la usa.

Más detalles en la [Guía del administrador](docs/es/admin-guide.md#seguridad-de-las-cuentas).

## Limitaciones conocidas

- Los navegadores necesitan un certificado de confianza en los dos nombres de host. Con un
  certificado autofirmado, el drive se queda en "Cargar el disco" en Chrome.
- Dex necesita el atributo `displayName`. La cuenta integrada `Administrator` de un dominio
  Samba no tiene ninguno y no puede iniciar sesión. Use una cuenta normal.
- Las opciones de invitados solo actúan en el navegador. Un cliente modificado puede seguir
  guardando datos en el servidor. Lo mismo vale para los interruptores de dos factores ocultos
  de CryptPad.
- `reset-otp` necesita el nombre de inicio de sesión exacto, con las mismas mayúsculas y
  minúsculas, de un usuario que haya iniciado sesión una vez.
- Euro-Office descarga varios cientos de MB en el primer arranque después de activarlo.

## Pruebas

Las pruebas de Robot Framework de [tests/](tests/) se ejecutan en la CI en un nodo NS8 nuevo.
Instalan el módulo, comprueban que se rechaza un dominio de usuarios desconocido, vuelven a
leer la configuración, comprueban las opciones de seguridad de las cuentas y `reset-otp`, y
después eliminan el módulo. Los documentos y Let's Encrypt no están cubiertos: necesitan un
nombre DNS público. Pruébelos a mano en un nodo.

Ejecute la batería contra su propio nodo con:

```sh
./test-module.sh <NODE_ADDR> ghcr.io/stephdl/cryptpad:latest
```

Las pruebas unitarias de [tests/unit/](tests/unit/) comprueban quién puede iniciar sesión, en OpenLDAP y Active Directory, y los archivos que el módulo escribe para Dex y CryptPad. Solo necesitan podman y se ejecutan con Python 3.11 y 3.13, como el núcleo de NS8:

```sh
tests/unit/run.sh
```

## Traducciones

La interfaz está traducida al inglés, francés, italiano, alemán, español, portugués, portugués
de Brasil y euskera, en `ui/public/i18n/<lang>/translation.json`. Este README y las páginas de
`docs/` están traducidos al francés, español, italiano y alemán, en `README.<lang>.md` y
`docs/<lang>/`.
