# Repisa

Dos carpetas en tu escritorio de Linux para usar con iCloud Drive y las fotos de iCloud.
Es un proyecto independiente: Apple no lo ha autorizado, patrocinado ni aprobado.

Arrastras archivos y van a iCloud; lo que guardas en el iPhone aparece solo.

- **iCloud Drive** funciona en los dos sentidos: copiar, mover, renombrar y borrar.
- **iCloud Photos** es para ver y copiar tus fotos. No se puede escribir en ella.
- **La contraseña se guarda cifrada**, con su clave en el llavero de tu escritorio.
- **No insiste.** Apple puede bloquear una cuenta si se intenta entrar muchas veces:
  hace como mucho cuatro intentos por hora y te avisa cuando hace falta otro código.
- **No se pierde nada sin avisar.** Con iCloud apagado la carpeta no existe, y no
  puedes cerrar la sesión si quedan archivos por subir.

Es un solo archivo de Python, sin dependencias. Lo difícil, hablar con Apple, lo hace
[rclone](https://rclone.org).

## Instalar

Necesitas un escritorio con systemd y [rclone](https://rclone.org/install/) 1.74 o más
nuevo; el de tu distribución puede ser más antiguo. En Ubuntu o Debian:

    sudo apt install fuse3 libsecret-tools libnotify-bin

Y después:

    curl -LO https://raw.githubusercontent.com/ChufyAG/repisa/main/repisa
    python3 repisa install

En el iPhone, activa Ajustes > tu nombre > iCloud > **Acceder a datos de iCloud en la
web**. Luego abre **Repisa** en el menú de aplicaciones y escribe tu cuenta de Apple,
la contraseña y el código. Las contraseñas de app no sirven.

## Conviene saber

- Los cambios del iPhone tardan hasta un minuto en verse. Lo que copias empieza a
  subirse a los 3 segundos, y sigue después de reiniciar.
- La sesión dura unos 30 días. Al caducar te avisa y solo pide el código.
- Borrar aquí borra en iCloud, que lo guarda 30 días en «Eliminado recientemente».
  Para eso hay un archivo oculto en iCloud Drive, `.Trash-1000`: no lo borres.
- Guarda en el disco hasta 10 GB de lo que abres en cada carpeta.
- Los documentos de Pages, Numbers y Keynote pueden fallar al copiarlos.
- Para ver las fotos HEIC en Ubuntu: `sudo apt install libheif-plugin-libde265`.
- El llavero de iCloud no está incluido: Apple no lo ofrece en Linux.

Si algo falla, mira `repisa status` y
`journalctl --user -u repisa@drive -n 30`. No publiques tu cuenta de Apple ni
los archivos de `~/.config/repisa`.

Para quitarlo: `repisa uninstall`. Tus archivos de iCloud no se tocan.

## Antes de usarlo

Repisa es para tu propia cuenta, con tu contraseña y tu código. Entra por la misma puerta
que la página icloud.com, mediante rclone, y Apple no da soporte a eso. Las
[condiciones de iCloud](https://www.apple.com/legal/internet-services/icloud/) prohíben
interferir en el servicio, y cuentan como tal entrar por medios automatizados. No aclaran
si un programa como este entra ahí, y Apple puede suspender las cuentas que las incumplan.
Léelas y decide tú; no tengas en iCloud la única copia de nada.

## Estado

Es un proyecto nuevo: se ha usado con una cuenta real en Ubuntu 26.04 con GNOME, en la
versión de la que sale esta. Otras distribuciones y escritorios están sin probar.

Licencia MIT. iCloud, iCloud Drive e iPhone son marcas de Apple Inc., registradas en
EE. UU. y en otros países y regiones.
