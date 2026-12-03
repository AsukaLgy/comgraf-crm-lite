# Instalación de COMGRAF CRM

Esta guía describe una **instalación nueva de producción** en Debian/Linux con Docker Compose o Portainer. Sigue solo uno de los recorridos de despliegue. No uses este procedimiento para actualizar una instalación existente: consulta [Operación](OPERACION.md).

La imagen construye la interfaz React y contiene las dependencias de producción de FastAPI. En el servidor no necesitas instalar Node ni Python para ejecutar el CRM. Para preparar una instalación sí necesitas Python 3 y `mkcert`; el despliegue manual requiere Docker Engine y el plugin Compose v2. Se necesita acceso a Internet para clonar el repositorio, descargar las imágenes y construir la aplicación.

## 1. Preparación común

### 1.1 Confirma que es una instalación nueva

Usa un host o un proyecto Docker sin una instalación COMGRAF anterior. La base de datos y los archivos se almacenan en volúmenes persistentes; no inicialices este Stack sobre volúmenes existentes. El instalador manual se detiene si detecta volúmenes Compose `comgraf_mysql_data`, `comgraf_uploads` o `comgraf_mail_secrets`. El modo Portainer no puede hacer esa comprobación desde el instalador, así que verifica los volúmenes en Portainer antes de desplegar.

### 1.2 Prepara el host Docker

1. Instala Docker Engine siguiendo la [guía oficial de Docker para Debian](https://docs.docker.com/engine/install/debian/).
2. Para el recorrido manual, instala y verifica el [plugin Docker Compose](https://docs.docker.com/compose/install/linux/). Portainer administra el Stack desde su interfaz.
3. Instala Python 3 y `mkcert` siguiendo la [guía oficial de mkcert](https://github.com/FiloSottile/mkcert#installation). No ejecutes `mkcert -install` para instalar el CRM: el script crea los certificados, pero no hace falta instalar una CA del sistema.
4. Elige el nombre DNS o la IP que los usuarios escribirán en el navegador. El nombre debe resolver al servidor desde sus dispositivos. Para HTTPS privado con `mkcert`, cada dispositivo cliente deberá confiar en el certificado raíz generado.
5. Decide en qué interfaz escuchar:
   - Solo en el mismo servidor: `127.0.0.1`.
   - Acceso LAN: `0.0.0.0`; restringe los puertos de entrada con el firewall a la red de confianza. No expongas el puerto interno 8000.

Los puertos publicados por defecto son HTTPS `443` y redirección HTTP `8080`. Si están ocupados, cambia `HTTPS_PORT` o `HTTP_REDIRECT_PORT` en las variables del Stack o en `.env` antes del despliegue.

### 1.3 Obtén el proyecto

En el host Docker, elige una carpeta estable que no vayas a mover y clona el repositorio:

```sh
git clone https://github.com/AsukaLgy/comgraf-crm-lite.git
cd comgraf-crm-lite
```

Los ejemplos usan `crm.interno` como nombre y `0.0.0.0` para LAN. Sustitúyelos por los valores reales de tu red.

## 2. Recorrido A: instalación manual con Docker Compose

Haz estos pasos desde la raíz del checkout en el servidor Docker.

1. Comprueba que Docker y Compose responden:

   ```sh
   docker info
   docker compose version
   ```

2. Genera los secretos, el archivo privado `.env` y el certificado HTTPS; el instalador valida Compose, construye las imágenes e inicia los servicios:

   ```sh
   scripts/install-docker.sh --host crm.interno --bind 0.0.0.0
   ```

   Para uso solo local, omite `--bind 0.0.0.0`. El script requiere Python 3 y `mkcert`. Crea contraseñas aleatorias para MySQL, guarda `.env` con permisos `0600` y no reemplaza un `.env` ya existente. Si ya existe, detente y revisa la configuración; no lo borres para forzar una instalación.

3. Configura el firewall para permitir desde la red autorizada los puertos 443 y 8080 (o los puertos que hayas elegido). No publiques 8000 ni 3306.
4. Comprueba el estado de los servicios:

   ```sh
   docker compose ps
   ```

   Espera a que `db`, `app` y `https_proxy` aparezcan como `healthy` o `running` según su healthcheck. Si alguno no está saludable, revisa `docker compose logs --tail=100 db app https_proxy` antes de continuar.
5. Copia el certificado raíz público `.runtime/camera-https/rootCA.crt` a cada dispositivo que deba abrir el CRM e instálalo como CA de confianza siguiendo el procedimiento de ese sistema operativo. **No compartas** `.env`, `rootCA-key.pem` ni `.runtime/camera-https/server/comgraf-key.pem`.
6. Abre `https://crm.interno` (o el nombre/IP configurado) desde la red permitida. HTTP en el puerto 8080 redirige a HTTPS.
7. Crea la primera cuenta desde el panel de acceso. Con la base vacía, el panel pide nombre, usuario y contraseña de administrador; al finalizar inicia la sesión. Consulta la advertencia de seguridad en [Alta inicial y seguridad](#alta-inicial-y-seguridad).

El servicio `app` aplica las migraciones Alembic pendientes antes de quedar saludable. Una instalación nueva empieza sin datos de demostración.

### Recuperación del alta desde la terminal

Si el panel web no está disponible, el CLI permite crear el administrador desde una terminal interactiva:

```sh
docker compose exec app python -m app.cli create-admin
```

La contraseña se solicita de forma interactiva y no se imprime. Esta acción solo está disponible mientras no exista una cuenta.

## 3. Recorrido B: instalación desde Portainer

Este recorrido usa un Stack de Portainer desde Git y supone que Portainer administra un endpoint Docker Standalone local con acceso al checkout y a los archivos montados. La preparación de certificados debe hacerse en el mismo host Docker donde se desplegará el Stack, no en una computadora cuya ruta local no exista para el daemon.

### 3.1 Prepara variables y TLS en el host Docker

1. En el host Docker, instala Git, Python 3 y `mkcert`, y clona el proyecto en una carpeta estable como se indica en [Obtén el proyecto](#13-obtén-el-proyecto). Docker debe estar instalado; no necesitas iniciar servicios con Compose desde esta carpeta.
2. Desde la raíz del checkout, ejecuta el modo de preparación para Portainer:

   ```sh
   scripts/install-docker.sh --host crm.interno --bind 0.0.0.0 --portainer
   ```

   Este modo genera `.env` y los certificados; **no despliega ni inicia contenedores** y no revisa si ya existen volúmenes. Antes de seguir, verifica en Portainer que el endpoint no tenga volúmenes `comgraf_mysql_data`, `comgraf_uploads` o `comgraf_mail_secrets` de una instalación anterior.

3. Conserva el checkout en la misma ruta. El archivo `.env` generado contiene rutas TLS absolutas que deben apuntar a los certificados del host Docker:

   ```text
   <checkout>/.runtime/camera-https/server/comgraf.pem
   <checkout>/.runtime/camera-https/server/comgraf-key.pem
   ```

   Si mueves el checkout o despliegas en otro host, vuelve a preparar TLS en el host destino y actualiza `TLS_CERT_PATH` y `TLS_KEY_PATH`. El daemon debe poder leer ambos archivos; la clave privada no debe ser descargable desde el repositorio ni compartirse.

### 3.2 Crea y despliega el Stack

1. En Portainer, abre **Stacks → Add stack** y selecciona el método **Repository**.
2. Configura el repositorio `https://github.com/AsukaLgy/comgraf-crm-lite.git`, elige la rama que deseas instalar y usa `compose.yaml` como archivo Compose. Para instalaciones repetibles, anota el commit elegido.
3. En **Environment variables**, carga el `.env` generado de forma segura si tu versión de Portainer ofrece esa opción; de lo contrario, copia sus pares `CLAVE=VALOR` en el editor de variables del Stack. No lo subas a Git, no lo pegues en incidencias ni lo incluyas en capturas. Revisa que estén presentes al menos:

   - `MYSQL_PASSWORD`
   - `MYSQL_ROOT_PASSWORD`
   - `HTTPS_HOST`
   - `HTTPS_BIND`
   - `HTTP_BIND`
   - `TLS_CERT_PATH`
   - `TLS_KEY_PATH`

   Conserva `MYSQL_DATABASE=comgraf` y `MYSQL_USER=comgraf`, salvo que hayas cambiado esos valores deliberadamente. `HTTPS_PORT` y `HTTP_REDIRECT_PORT` pueden omitirse si usarás los puertos predeterminados. La lista completa de valores y sus predeterminados está en [.env.example](../.env.example).

4. Revisa que HTTPS y HTTP estén disponibles en el host Docker y que `HTTPS_BIND` y `HTTP_BIND` tengan el valor elegido. `0.0.0.0` publica en todas las interfaces; limita el acceso mediante firewall.
5. Despliega el Stack. Portainer construirá la imagen `app` desde el `Dockerfile`; la primera construcción puede tardar mientras descarga dependencias e imágenes.
6. En **Containers**, espera a que `db` y `app` estén saludables y que `https_proxy` esté activo (el proxy no define un healthcheck propio). Si hay errores, revisa los logs de esos tres contenedores. Si Caddy informa que no encuentra el certificado, confirma que las rutas de los dos archivos sean absolutas y visibles desde el host Docker.
7. Instala el certificado raíz público `.runtime/camera-https/rootCA.crt` en los dispositivos clientes, restringe la red al operador que realizará el alta inicial y abre `https://crm.interno`.
8. Crea la primera cuenta administradora desde el panel de acceso. Para recuperación desde Portainer, abre una consola interactiva del contenedor `app` y ejecuta `python -m app.cli create-admin`.

Portainer documenta limitaciones para construir Dockerfiles al desplegar Stack en endpoints Docker remotos, especialmente en versiones recientes. Usa este flujo Git con un endpoint Docker Standalone local que pueda construir el contexto del repositorio. Para un endpoint remoto, prepara una imagen de producción en un registro accesible y una definición de Stack que use esa imagen; el `compose.yaml` actual está configurado con `build:` y no ofrece por sí solo esa ruta. Revisa la [nota de Portainer sobre Compose con build](https://docs.portainer.io/faqs/known-issues/docker-compose-files-including-build-steps-fail) antes de elegir ese despliegue.

**Compatibilidad del servidor:** el Stack estándar usa `mysql:8.4.11`, que se basa en Oracle Linux 9 y necesita CPU x86-64-v2. El proyecto documenta que un Core 2 Duo E6320 no cumple ese requisito en [Perfil LAN ligero](LAN_LIGERO.md#compatibilidad-del-cpu-y-selección-de-mysql). En ese hardware MySQL puede terminar con `Illegal instruction` y Portainer mostrar `db` como `unhealthy`; no continúes reintentando este Stack estándar. El perfil LAN ligero usa otra imagen MySQL compatible con CPUs antiguas, pero requiere configuración de almacenamiento, variables e imágenes distinta y no es intercambiable con estos pasos de Portainer.

El Stack monta `scripts/Caddyfile` desde el checkout Git. Al actualizar el Stack desde Git, vuelve a desplegar con reconstrucción de imagen y recreación forzada para que Portainer vuelva a montar el archivo actualizado. Consulta también la [nota de Portainer sobre montajes relativos en actualizaciones Git](https://docs.portainer.io/faqs/troubleshooting/stacks-deployments-and-updates/empty-relative-bind-mounts).

## 4. Alta inicial y seguridad

- No hay usuarios ni contraseñas predeterminados. El primer administrador se crea en el panel general del CRM cuando la base no contiene usuarios; la contraseña se almacena como hash y el alta inicial se cierra cuando se crea la primera cuenta.
- Antes de completar ese alta, cualquier persona que pueda alcanzar el panel podría intentar reclamar la cuenta administradora. Mantén el CRM en loopback o restringe temporalmente el acceso LAN mediante firewall hasta que el operador autorizado termine la configuración.
- Conserva `COOKIE_SECURE=true` y utiliza HTTPS en una instalación operativa. No publiques directamente el puerto interno 8000.
- `mkcert` genera una CA local. Instala solo el certificado raíz público `rootCA.crt` en dispositivos confiables. Mantén protegidos `.env`, `rootCA-key.pem` y la clave privada del servidor.
- El instalador no instala Docker ni `mkcert` en el sistema operativo, no despliega remotamente, no crea la cuenta administradora y no realiza copias de seguridad.

## 5. Verificación y solución de problemas

| Síntoma | Qué revisar |
| --- | --- |
| El instalador dice que `.env` ya existe | No se sobrescribe por seguridad. Revisa el archivo de forma local y decide si corresponde reutilizar esa instalación; no borres secretos a ciegas. |
| El instalador encuentra volúmenes existentes | Detente. No ejecutes una instalación nueva sobre esos datos. Para una instalación existente, sigue [Operación](OPERACION.md). |
| `db` aparece como `unhealthy` en Portainer | Abre **Containers → comgraf-db-1 → Logs** y **Inspect → State → Health → Log**. `Illegal instruction` indica incompatibilidad de CPU con `mysql:8.4.11`; `Access denied` orienta a credenciales o a un volumen inicializado antes con otra contraseña; errores de espacio/permisos aparecen en los logs de MySQL. No borres ni recrees el volumen para ocultar el error. El healthcheck ahora concede 60 segundos de gracia a la inicialización; esa espera no soluciona incompatibilidad de CPU ni credenciales incorrectas. |
| El servicio `app` no queda saludable | Revisa primero que `db` esté saludable; después revisa los logs de `app`. El arranque aplica migraciones antes de servir. |
| El navegador no confía en HTTPS | Instala `rootCA.crt` en el dispositivo cliente; no uses ni copies `rootCA-key.pem`. |
| Portainer no encuentra TLS o Caddyfile | Comprueba el montaje en el host Docker, las rutas absolutas de TLS y que el checkout Git permanezca en una ruta persistente. |
| Puerto 443 o 8080 ocupado | Cambia `HTTPS_PORT` o `HTTP_REDIRECT_PORT` en las variables antes de desplegar y permite el nuevo puerto en el firewall. |
| No aparece el formulario de primer administrador | Comprueba que la base conectada sea la nueva y que las migraciones hayan finalizado. Si ya existe un usuario, el alta inicial queda cerrada. |

## 6. Actualización y conservación de datos

Antes de actualizar, respalda la base de datos y los archivos, revisa el cambio de versión y confirma que el respaldo se pueda restaurar. En Compose manual, reconstruye con `docker compose up -d --build` después del respaldo. En Portainer, revisa el commit y vuelve a desplegar con reconstrucción y recreación forzada. Para los detalles de respaldo y recuperación, sigue [Operación](OPERACION.md).

Los datos MySQL (`mysql_data`), los archivos cargados (`uploads`) y los secretos de correo (`mail_secrets`) usan volúmenes nombrados. Respalda y restaura MySQL y archivos juntos; guarda `.env` aparte con permisos restrictivos. Sigue [Respaldo y recuperación](OPERACION.md#respaldo-y-recuperación). **Nunca ejecutes `docker compose down -v`** para actualizar: elimina los volúmenes.
