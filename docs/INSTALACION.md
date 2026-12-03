# Instalación de COMGRAF CRM

Guía para una instalación nueva de producción en Debian/Linux usando Docker Compose o Portainer. La imagen construye la interfaz y contiene las dependencias bloqueadas de la API; no hace falta instalar Node ni Python en el servidor. Se requiere Docker Engine con el plugin Docker Compose v2, conexión a Internet para descargar imágenes y construir la primera imagen, y `mkcert` para crear el certificado HTTPS de una instalación LAN privada.

## Docker Compose en el servidor

1. Instala Docker Engine y el plugin Compose v2 siguiendo la guía oficial para tu versión de Debian. Clona el repositorio en un directorio de instalación estable y entra en él.
2. Instala `mkcert` en el servidor desde su guía oficial. El instalador crea contraseñas aleatorias, un `.env` privado que no reemplaza si ya existe, y un certificado local para el nombre/IP elegido.
3. Ejecuta, sustituyendo el nombre por la IP del servidor o un DNS que resuelva desde los dispositivos clientes:

   ```sh
   scripts/install-docker.sh --host 192.168.1.20 --bind 0.0.0.0
   ```

   Para acceso solo desde el mismo servidor, omite `--bind` (escucha en `127.0.0.1`). Para LAN, limita el acceso a la red confiable mediante el firewall del servidor. El script se detiene si encuentra volúmenes Compose con datos existentes; no los borra ni los reutiliza silenciosamente.

4. En cada dispositivo cliente que deba confiar en el HTTPS privado, instala el certificado raíz público indicado por el script (`.runtime/camera-https/rootCA.crt`). No compartas `rootCA-key.pem`, la clave privada del certificado del servidor ni `.env`.
5. Cuando `app` esté saludable, abre la URL del CRM. Si la base aún no tiene usuarios, el panel general mostrará el formulario para crear el primer administrador. Al guardar, la sesión se inicia automáticamente.

La consola de Portainer ofrece un mecanismo alternativo de recuperación si la interfaz no está disponible. La contraseña se solicita de forma interactiva y no se guarda en texto:

   ```sh
   docker compose exec app python -m app.cli create-admin
   ```

6. Abre `https://192.168.1.20` desde un cliente que confíe en el certificado. HTTP en el puerto 8080 redirige a HTTPS en el 443. Cambia estos puertos en `.env` si ya están ocupados y vuelve a desplegar con `docker compose up -d`.

El arranque de la API aplica migraciones Alembic pendientes antes de marcar el servicio saludable. La primera instalación comienza con la base vacía; no se carga información de demostración.

## Portainer

Prepara los secretos y certificados en el host Docker (o en un checkout persistente visible para el daemon):

```sh
scripts/install-docker.sh --host crm.interno --bind 0.0.0.0 --portainer
```

En Portainer, crea un Stack desde el repositorio Git y elige `compose.yaml`. Carga el `.env` generado en la sección de variables del Stack o define allí sus variables; no subas `.env` al repositorio. Como mínimo configura `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `HTTPS_HOST`, `HTTPS_BIND`, `HTTP_BIND`, `TLS_CERT_PATH` y `TLS_KEY_PATH`. Conserva `MYSQL_DATABASE=comgraf` y `MYSQL_USER=comgraf`, salvo que hayas cambiado esos valores de forma deliberada. Las rutas TLS son absolutas en el host Docker y visibles para Docker; si cambia el checkout, actualiza ambas rutas. La instalación desde Git está pensada para un endpoint Docker Standalone local que pueda construir el `Dockerfile`. La documentación de Portainer registra limitaciones al construir en endpoints Docker remotos; en ese caso primero construye y publica la imagen en un registro accesible y configura el Stack para usar esa imagen.

El Stack monta `scripts/Caddyfile` desde el checkout Git. Al actualizar desde Git, activa una reconstrucción y recreación forzada de los servicios para que Portainer vuelva a montar los archivos del checkout recién descargado. Esta precaución sigue el comportamiento descrito en la [guía de Portainer para despliegues Git](https://docs.portainer.io/faqs/troubleshooting/stacks-deployments-and-updates/empty-relative-bind-mounts).

El destino predeterminado de Docker Compose es producción. No selecciones el target `test`. Al entrar al CRM se muestra la configuración inicial si MySQL todavía no contiene usuarios; la contraseña se guarda como hash y el alta crea la sesión. Si el panel no está disponible, usa la consola del contenedor `app` y ejecuta `python -m app.cli create-admin` con una terminal interactiva. La base MySQL y los adjuntos usan volúmenes persistentes nombrados.

## Actualizar y proteger los datos

Para una actualización manual, respalda primero la base y los adjuntos, revisa los cambios publicados y luego ejecuta `docker compose up -d --build`. La aplicación ejecutará las migraciones al iniciar. En Portainer, revisa el commit del repositorio y vuelve a desplegar el Stack habilitando la reconstrucción de imágenes. No uses `docker compose down -v`: elimina volúmenes y datos.

Los datos de MySQL (`mysql_data`), archivos (`uploads`) y secretos de correo (`mail_secrets`) viven en volúmenes separados. Respalda y restaura MySQL y los archivos juntos; guarda `.env` aparte con permisos restrictivos. Sigue el procedimiento y las verificaciones de restauración de [Operación](OPERACION.md#respaldo-y-recuperación). No ejecutes la instalación inicial sobre volúmenes existentes: para migrar una instalación, sigue el procedimiento de actualización y recuperación.

## Límites y seguridad

- El instalador no instala Docker ni `mkcert` en el sistema operativo, no despliega a un servidor remoto y no crea el usuario administrador. Son pasos deliberados del operador.
- `--bind 127.0.0.1` restringe el acceso al servidor. Para LAN usa `--bind 0.0.0.0` y controla la red con firewall; nunca publiques la app directamente por el puerto 8000.
- Mientras no exista ninguna cuenta, cualquier persona que alcance el panel podría reclamar la primera cuenta administradora. Restringe la red al operador que hará la instalación hasta completar el alta; el servidor desactiva el registro inicial después de crear el primer usuario.
- `mkcert` crea una autoridad local de confianza. Cada dispositivo cliente debe confiar en el certificado raíz para evitar advertencias. Para acceso público o un dominio gestionado, usa un certificado emitido por una autoridad adecuada y configura `TLS_CERT_PATH`/`TLS_KEY_PATH` con sus rutas protegidas.
- Mantén `COOKIE_SECURE=true`. No desactives HTTPS en una instalación operativa.
- Las operaciones de actualización pueden cambiar el esquema de MySQL. Una imagen anterior por sí sola no revierte migraciones; conserva un respaldo verificado antes de actualizar.
