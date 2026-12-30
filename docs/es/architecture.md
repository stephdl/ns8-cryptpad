# Arquitectura

[English](../architecture.md) · [Français](../fr/architecture.md) · **Español** · [Italiano](../it/architecture.md) · [Deutsch](../de/architecture.md)

Esta página es para los desarrolladores y para los administradores que depuran el módulo.

## Red

El módulo pide tres puertos TCP, que se leen de `TCP_PORTS` cada vez: una clonación o una
restauración recibe puertos nuevos. Traefik publica tres rutas:

| Ruta | Host | Destino |
| --- | --- | --- |
| `<module_id>` | host principal | puerto principal de CryptPad |
| `<module_id>-sandbox` | host sandbox | puerto sandbox de CryptPad |
| `<module_id>-dex` | host principal, ruta `/dex` | Dex |

Todas las rutas redirigen HTTP a HTTPS. CryptPad necesita HTTPS en los dos orígenes.

## Componentes

Un pod rootless ejecuta dos contenedores, más el contenedor infra del pod:

- `cryptpad-app`: la imagen oficial de CryptPad con el
  [plugin SSO](https://github.com/cryptpad/sso) oficial añadido, véase
  `cryptpad-app/Containerfile`.
- `dex-app`: [Dex](https://dexidp.io), un proveedor de OpenID Connect conectado al dominio de
  usuarios de NS8 a través de ldapproxy.

### Unidades de systemd

| Unidad | Función |
| --- | --- |
| `cryptpad.service` | El pod. |
| `cryptpad-app.service` | CryptPad. Prepara los volúmenes y el decreto `RESTRICT_REGISTRATION` antes de arrancar. |
| `dex-app.service` | Dex. |
| `cryptpad-ldap-group.timer` | Ejecuta `cryptpad-apply-config` cada 15 minutos para actualizar el grupo de acceso. |

`configure-module` habilita y reinicia el pod y los dos contenedores por su nombre.

## Inicio de sesión

CryptPad está configurado de forma predeterminada solo con SSO (`enforced: true`,
`cpPassword: false`). En el primer inicio de sesión, el servidor crea una semilla de claves
aleatoria para la cuenta y la guarda en el volumen `data`. El navegador deriva las claves de la
cuenta a partir de esa semilla y de la contraseña de CryptPad, vacía de forma predeterminada.
Un cambio de contraseña en el dominio de usuarios no cambia las claves.

`CRYPTPAD_PASSWORD=yes` define `cpPassword: true` con `forceCpPassword: false`: una cuenta SSO
puede añadir una contraseña de CryptPad desde sus ajustes. El servidor registra entonces
`password: true` para la cuenta y la pide después de Dex. Esto no se puede deshacer desde el
módulo.

`CRYPTPAD_LOCAL_ACCOUNTS=yes` define `enforced: false`. El formulario de contraseña vuelve a
mostrarse, y CryptPad acepta enlaces de invitación. El registro sigue cerrado por el decreto
que se describe más abajo.

`DEX_OTP=yes` añade un autenticador TOTP y `sessions` a la configuración de Dex, y
`DEX_SESSIONS_ENABLED=true` a su entorno: Dex rechaza una sección `mfa` sin él. Dex guarda los
secretos en `user_identity.mfa_secrets` en `dex.db`. La acción `reset-otp` borra esa columna,
porque la imagen de Dex no tiene ningún cliente de API y su API gRPC está desactivada.

La imagen parchea `www/settings/inner.js` para ocultar el bloque 2FA de CryptPad a las cuentas
SSO cuando `cpPassword` está desactivado. El bloque pide la contraseña de CryptPad, que estas
cuentas no tienen. `application_config.js` oculta el interruptor "force 2FA" del panel de
administración, y `cryptpad-prepare-volumes` añade `ENFORCE_MFA false` cuando el último decreto
de este tipo es true.

CryptPad identifica una cuenta SSO por el claim `sub` de Dex. El claim contiene el id del
conector, que está fijado a `ldap`. Cambiarlo dejaría huérfanas todas las cuentas.

Imponer el SSO solo oculta el formulario de contraseña. El módulo también escribe el decreto
`RESTRICT_REGISTRATION`, así el servidor rechaza las cuentas con contraseña local.

Dex lee los usuarios a través de ldapproxy. El atributo de inicio de sesión es `uid` para
OpenLDAP y `sAMAccountName` para Samba. El nombre procede de `displayName`, que Dex por tanto
exige. Dex también exige un correo: el módulo construye uno a partir del nombre de inicio de
sesión y el nombre del dominio, porque CryptPad no lo usa. El grupo de acceso se convierte en
un filtro LDAP sobre los miembros.

## Archivos de configuración

`bin/cryptpad-apply-config` escribe todos los archivos generados. Se ejecuta desde
`configure-module`, el evento `user-domain-changed`, el temporizador del grupo de acceso y la
actualización del módulo. Solo reescribe un archivo cuando cambia su contenido, y solo reinicia
el contenedor cuyos archivos han cambiado.

| Archivo | Contenido |
| --- | --- |
| `dex/config.yaml` | Emisor, conector LDAP, filtro del grupo de acceso. |
| `cryptpad/config.js`, `cryptpad/infra.js` | Orígenes, rutas, claves de administrador. |
| `cryptpad/sso.js` | Ajustes del plugin SSO. Omite la comprobación TLS hacia Dex cuando Let's Encrypt está desactivado. |
| `cryptpad/application_config.js` | Opciones de invitados, montado en `/cryptpad/customize/application_config.js`. |
| `secrets/dex.env`, `secrets/cryptpad.env` | Secreto de cliente OIDC y contraseña de enlace (bind) de LDAP. |

`create-module` genera el secreto de cliente OIDC una sola vez en `secrets/oidc.env`, con modo
0600. Nunca se vuelve a generar: Dex y CryptPad deben coincidir en él.

## Estado de Let's Encrypt

`TRAEFIK_LETS_ENCRYPT` solo se escribe después de que `set_route` tenga éxito para todas las
rutas, así que solo es `True` cuando existen los dos certificados. `get-configuration` también
comprueba que las dos rutas de Traefik tienen `lets_encrypt` activado en el host configurado.
El módulo tiene `routeadm` en Traefik, no `certadm`, así que no puede llamar a
`get-certificate`.

La restauración, la clonación y el traslado ponen primero `TRAEFIK_LETS_ENCRYPT` a `False`, y
llaman a `configure-module` con `lets_encrypt: false`.

## Copia de seguridad y restauración

`etc/state-include.conf` incluye `state/secrets/oidc.env` y los volúmenes `blob`, `block`,
`data` y `datastore`.

La etiqueta `org.nethserver.volumes` enumera `blob`, `data` y `datastore`, así el núcleo puede
colocarlos en un disco adicional durante la instalación.

`dex-data` se incluye en la copia de seguridad: su `dex.db` contiene los secretos del código de
un solo uso. Sin él, una restauración permitiría que la primera persona con la contraseña de un
usuario registrara un autenticador nuevo. También contiene las sesiones y las claves de firma,
lo que solo significa que los usuarios vuelven a iniciar sesión después de una restauración.

No se incluyen en la copia de seguridad: `customize` (se regenera en cada arranque),
`office-dist` y `office-conf` (se descargan de nuevo).

`restore-module/06copyenv` copia la configuración desde el entorno de la copia de seguridad.
`restore-module/50configure` y `clone-module/50configure` comparten `pypkg/cryptpad_copy.py`.
Este ejecuta `configure-module` con todos los ajustes del origen y `lets_encrypt: false`. Un
origen que nunca se configuró da una copia sin configurar.

`configure-module` acepta los nombres de host guardados aunque otra instancia los use, y el
dominio de usuarios guardado aunque no esté en el clúster. Un valor nuevo sí se comprueba.

Sin el dominio, `cryptpad-apply-config` escribe una configuración de Dex que no coincide con
nadie, así que los servicios arrancan. El núcleo se niega a vincular un dominio que falta:
`cryptpad-domain-changed` lo vincula cuando vuelve, y después aplica la configuración. Se
ejecuta con `service-ldap-changed` (vuelve un dominio interno) y con `user-domain-changed` (uno
externo).

## Acciones

| Acción | Función |
| --- | --- |
| `configure-module` | Validar, escribir el entorno, definir las rutas, vincular el dominio de usuarios, escribir los archivos, iniciar los servicios. |
| `get-configuration` | Leer la configuración, con el estado real de Let's Encrypt. |
| `create-module` | Generar el secreto de cliente OIDC. |
| `clone-module`, `restore-module` | Copiar la configuración, desactivar Let's Encrypt, configurar. |
| `destroy-module` | Liberar la vinculación con el dominio de usuarios. |

La página Configuración enumera los grupos de un dominio de usuarios con la acción de clúster
`list-domain-groups`.

## Versiones

`build-images.sh` fija CryptPad, el plugin SSO, Dex, Node.js y Corepack. Renovate los lee.
CryptPad y el plugin SSO avanzan juntos, así que sus actualizaciones no se fusionan
automáticamente.
