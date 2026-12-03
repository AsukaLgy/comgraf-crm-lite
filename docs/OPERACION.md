# Operación de COMGRAF CRM

Esta es la guía vigente para desarrollo, actualización y recuperación. El servidor de la imprenta usa el perfil `compose.low-resource.yaml`, el wrapper `scripts/low-resource-compose.sh` y el checkout `/opt/comgraf-beta/lite`. Los documentos de migraciones anteriores describen decisiones históricas; no son instrucciones alternativas para actualizar esa instalación.

Para instalar el CRM por primera vez en otro host mediante Compose o Portainer, sigue [Instalación](INSTALACION.md). No uses el instalador inicial para actualizar `/opt/comgraf-beta/lite`.

## Mapa del proyecto

| Ruta | Responsabilidad |
| --- | --- |
| `frontend/src/` | React; `App.jsx` enruta y controla la navegación, `domain.js` mantiene etiquetas y opciones, `api.js` concentra contrato HTTP, fechas y moneda. `CasePage.jsx` coordina el detalle y `CaseDialogs.jsx` reúne sus modales; `CasePrintSheet.jsx` y `PrintDocument.jsx` comparten la ficha y aíslan la impresión. |
| `backend/app/routers/` | Endpoints FastAPI, autenticación y permisos de entrada. |
| `backend/app/services.py`, `service_events.py`, `deletion.py` | Coordinación de reglas, eventos y ciclo de vida, y eliminación definitiva. |
| `backend/app/repository.py`, `repository_finance.py`, `models.py`, `schemas.py` | Consultas, proyecciones financieras, tablas SQLAlchemy y validación Pydantic. |
| `backend/migrations/versions/` | Revisiones Alembic incrementales; las aplicadas no se editan ni borran. |
| `backend/tests/`, `frontend/e2e/` | Pruebas MySQL con datos ficticios y recorridos de navegador. |
| `scripts/`, `docker/` | Arranque, respaldo, diagnóstico y perfil de contenedores. |

React llama a `/api` en el mismo origen; FastAPI consulta MySQL. La imagen Docker compila los recursos frontend y los sirve junto a la API. Para cambiar una operación, modifica contrato Pydantic, regla de servicio, endpoint y formulario, y añade pruebas de autorización/concurrencia. Las etiquetas visibles de etapa están en `frontend/src/domain.js` y `backend/app/schemas.py`; los códigos internos permanecen estables. Las migraciones se crean en `backend/` con `alembic revision -m "descripción"`, se revisan manualmente, se prueban con `alembic upgrade head` y `alembic check` **solo en una base aislada** antes de publicarse. El arranque `python -m app.start` aplica revisiones pendientes.

## Selección e impresión de varias OP

La pestaña Producción muestra todas las OP de la solicitud en una lista compacta. Cada fila indica número, productos, situación y fecha comprometida; «Ver orden» cambia la ficha y «Imprimir» abre esa OP. La seleccionada queda marcada. El selector de la barra de etapas y la lista controlan la misma OP. El enlace conserva `production_id` para recarga, historial y navegación atrás/adelante. En la página de impresión puedes cambiar de OP sin volver a la solicitud; espera a que cargue la nueva ficha y su QR antes de imprimir.

Todas las OP usan una sola ficha de media carta horizontal (8.5 × 5.5 pulgadas de contenido). La opción inicial imprime sobre papel Carta vertical, en la mitad superior; la opción media carta requiere que ese tamaño exista en el controlador. En el diálogo del navegador elige escala 100 %, desactiva encabezados y pies y confirma el tamaño elegido. Si los productos u observaciones no caben, la ficha continúa en otra página, repitiendo número y QR. La vista previa utiliza los mismos datos y composición. El impreso omite precios, saldos y, en CAI, cálculos de juegos y hojas. La impresión no modifica etapas ni entregas. Para una OP antigua sin captura de identidad se indican los datos actuales del cliente como respaldo; el tipo fiscal ausente se muestra «No especificado».

El bloque «Datos del cliente» separa Empresa, Nombre del cliente, RTN, Teléfono y Correo. Cada etiqueta permanece visible aunque el valor sea «—». Las nuevas OP capturan el nombre del perfil en `client_snapshot.client_name`, por separado del contacto, y lo conservan en reimpresiones aunque cambie el perfil. Si una OP anterior tiene snapshot sin `client_name`, solo ese nombre se toma del perfil actual y se indica su origen; los demás campos siguen saliendo del snapshot. Si ese snapshot omite otros campos, la ficha lo señala y no los completa con datos nuevos. Solo cuando no existe ningún snapshot se usa el perfil actual como respaldo identificado. No se elige automáticamente uno de varios contactos, teléfonos o correos registrados.

## Entrega, cobro y asignación

En «Listos para entregar», abre la OP y selecciona «Registrar entrega de OP completa». El resumen de cobro corresponde a la OP elegida: total, pagos recibidos, saldo, condición y vencimiento. Contado propone cobrar el saldo; se puede editar para pago parcial. Si queda saldo contado, escribe un motivo breve. Crédito vigente con vencimiento usa «Crédito acordado» automáticamente; crédito vencido exige explicación. Una OP pagada se entrega sin otro cobro. El botón final distingue cobro y saldo pendiente. La fecha y hora exactas, el autor y la OP quedan registrados. El cobro exige permiso financiero; Producción puede entregar sin cobro con motivo. Los anticipos y abonos independientes siguen disponibles antes y después de la entrega. Cuando todas las OP no anuladas estén entregadas, cada saldo esté resuelto y no queden tareas manuales, reclamos ni cotizaciones pendientes, la solicitud pasa automáticamente a Completado y atención Cerrado. Si queda deuda, devolución o trabajo independiente, permanece activa y la ficha muestra el motivo. Las solicitudes sin OP se completan manualmente. Una corrección posterior exige reactivar antes de modificar.

Solo el alta desde «Mis solicitudes» y sus subpestañas personales asigna al usuario. Producción, Bandeja general, Mi día y perfil del cliente crean sin asignar; Producción crea solicitud y OP juntas. Agregar otra OP no cambia el responsable de la solicitud. Una solicitud sin asignar puede verse en Bandeja general mientras su OP se ve en Producción: es el mismo trabajo en dos bandejas.

Al crear desde Producción, «Cliente y solicitud» pide cliente, asunto, descripción y prioridad; no se elige contacto. Se usan los datos generales del cliente y la nueva solicitud queda sin asignar. En una solicitud existente se conservan su responsable, contacto y contexto. Condición de pago y modalidad de entrega se eligen entre Contado/Crédito y Retiro en local/Entrega. Las etiquetas históricas siguen visibles al consultar registros anteriores.

El catálogo nuevo ofrece «Talonario CAI» y «Talonarios y facturas» con un único formulario compartido; el genérico no activa funciones fiscales. Juegos por talonario ofrece 25, 50 u otra cantidad entera de 1 a 10 000. Se guarda solo el número final. Juegos totales = talonarios × juegos; hojas terminadas = juegos totales × (original + copias). El precio sigue siendo cantidad de talonarios × precio por talonario. Los nombres CAI antiguos permanecen en cotizaciones y snapshots históricos; una OP nueva creada desde ellos usa «Talonario CAI». La ficha impresa conserva el QR y no añade juegos ni precios a la plantilla CAI.

Al elegir Talonario CAI o Talonarios y facturas en una fila nueva, la cantidad inicial es **1 talonario**. Si ya cambiaste la cantidad, pasar entre ambos productos conserva el número y las especificaciones compatibles. Talonario CAI exige elegir un tipo de documento fiscal por cada producto; empieza sin selección. Es una indicación del trabajo solicitado, no genera CAI, numeración ni autorizaciones SAR. Talonarios y facturas sigue siendo genérico y no pide ese dato. Una OP o cotización histórica sin tipo muestra «No especificado»; al crear una OP nueva desde una cotización antigua CAI, completa el tipo antes de confirmar. La cotización original permanece intacta.

El servidor rechaza cantidades de talonarios cero, fraccionarias o vacías; no las sustituye por 1. Si el formulario muestra un error de validación, corrige el campo indicado y vuelve a guardar. Si indica que el servidor local tiene un catálogo anterior, reinicia el proceso local con el código actualizado y comprueba que `/api/version` informe `catalog_revision: 3`; el contrato HTTP por sí solo no identifica esta revisión del catálogo. Si una respuesta se interrumpe después de guardar, reintenta sin cambiar el formulario: se conserva la misma clave de operación y no se crea otra solicitud.

La barra de etapas permite pulsar una etapa disponible para la OP seleccionada. El administrador puede cambiarla directamente; otros roles avanzan a la siguiente o registran un reclamo con motivo al retroceder. «Listo para entregar» exige la confirmación física del grupo o la liberación parcial autorizada para roles no administradores. El escáner y la confirmación manual siguen disponibles. Las fechas de entrega y vencimiento sin horario se presentan solo como fecha local de Tegucigalpa; actividad y auditoría conservan hora.

El panel de Indicadores muestra situación actual por solicitud u OP y cumplimiento de los últimos 30 días. Los enlaces abren bandejas filtradas por el mismo criterio. Los importes de cobranza son referencias operativas bajo permiso comercial; no son ingresos contables. La migración `018_optional_payment_due` permite dejar sin fecha un vencimiento no acordado; no modifica fechas ni snapshots históricos. Antes de aplicar una reversión de esquema, resuelve explícitamente las OP con vencimiento nulo.

## Desarrollo reproducible

Requisitos: Python 3.14, Node 24.11.1 (declarado en `frontend/.node-version`; Docker usa la serie 24), MySQL 8.4 y Docker Compose v2 si se usa contenedor. No existe usuario ni contraseña predeterminados. Usa Node 24 para `npm ci`, pruebas y build; no hace falta cambiar la instalación global del sistema.

1. Crea una base aislada con nombre terminado en `_test` y una cuenta MySQL de desarrollo. Copia `.env.example` a `.env` solo en la estación de desarrollo y configura credenciales y rutas. `.env`, `.runtime` y adjuntos están excluidos de Git; no los pegues en incidencias.
2. Instala dependencias bloqueadas desde la raíz:

   ```sh
   python3.14 -m venv .venv
   .venv/bin/python -m pip install -r backend/requirements-dev.lock.txt
   npm --prefix frontend ci --ignore-scripts
   ```

3. Desde `backend/`, con `MYSQL_DATABASE` apuntando **solo** a la base de desarrollo, ejecuta `../.venv/bin/python -m alembic upgrade head`. Inicia la API con `APP_HOST=127.0.0.1 APP_WORKERS=1 ../.venv/bin/python -m app.start`. Al abrir la interfaz con una base sin usuarios, el panel de acceso pide los datos para crear el primer administrador. Como alternativa de recuperación, ejecuta `../.venv/bin/python -m app.cli create-admin`; su bloqueo de transacción coincide con el del alta web.
4. En otra terminal ejecuta `npm --prefix frontend run dev`. Vite reenvía `/api` al proceso Python. Para servir la compilación desde Python, usa `npm --prefix frontend run build`.

Pruebas y comprobaciones:

```sh
cd backend
export TEST_MYSQL_DATABASE=comgraf_delete_test
export TEST_MYSQL_SERVER_UUID='uuid-copiado-del-mysql-desechable'
../.venv/bin/python -m pytest -q
../.venv/bin/python -m ruff check app tests ../scripts
cd ../frontend
npm run lint
npm run build
```

`conftest.py` exige `TEST_MYSQL_DATABASE` explícita, con sufijo `_test`, `TEST_MYSQL_SERVER_UUID` y, en desarrollo normal, un esquema distinto de `MYSQL_DATABASE`. Antes de Alembic o de limpiar tablas consulta `DATABASE()`, el host, el puerto y `@@server_uuid`; todos deben coincidir con el destino esperado. Obtén el UUID con una consulta de solo lectura al MySQL desechable y configura el valor copiado explícitamente en el entorno de pruebas. Si falta o no coincide, la ejecución se detiene antes de alterar tablas. El único caso que permite igualar los nombres de base es `LOW_RESOURCE_TEST_MODE=1`, emitido por `prepare-low-resource.py --test-mode` para un perfil bajo `.runtime/lan-light-test-data`; tras inicializar ese MySQL aislado, consulta allí `SELECT @@server_uuid`, agrega el resultado a `TEST_MYSQL_SERVER_UUID` en el `.env` del perfil y recrea el contenedor de pruebas para propagarlo. El wrapper verifica las rutas antes de iniciar Compose. El perfil operativo deja el destino y el UUID de pruebas vacíos, por lo que ejecutar pytest en él falla de forma segura. Los smoke tests de `frontend/e2e/*.mjs` usan respuestas ficticias y un servidor estático de `frontend/dist` en `127.0.0.1:4173`. La suite Playwright completa requiere una instancia aislada y las credenciales ficticias generadas por `backend/tests/seed_e2e.py`; nunca se ejecuta contra producción. `npm run format:check` aún detecta formato heredado en archivos existentes; no mezcles una reformateación masiva con cambios de negocio.

`backend/requirements.lock.txt` contiene solo dependencias del servicio. `backend/requirements-dev.lock.txt` instala el conjunto de desarrollo y pruebas. En Compose, el destino `app` es el predeterminado de producción; `prepare-low-resource.py --test-mode` y el wrapper seleccionan el destino `test` con una etiqueta de imagen separada. La imagen operativa normal no incluye pytest, httpx ni Ruff.

## Actualizar `/opt/comgraf-beta/lite`

Las siguientes acciones son **manuales** y requieren ventana de mantenimiento. No se ejecutan al consultar esta guía. Mantén la configuración local, Caddy, Tailscale y los volúmenes. El diagnóstico de solo lectura funciona desde cualquier directorio:

```sh
/opt/comgraf-beta/lite/scripts/diagnose-deployment.sh
```

1. **Revisa el punto de partida.** En `/opt/comgraf-beta/lite`, ejecuta `git branch --show-current`, `git rev-parse HEAD`, `git status --short` y el diagnóstico. Si hay cambios locales, comprende cada uno antes de continuar. El archivo `.runtime/low-resource/.env` es local y no debe reemplazarse.
2. **Respalda antes de migrar.** Detén `app` durante la copia consistente y conserva por separado SQL, adjuntos y configuración; sigue la sección siguiente. Verifica los archivos y una restauración aislada antes de avanzar.
3. **Descarga y compara.** `git fetch origin`; revisa `git log --oneline HEAD..origin/feat/order-print-preview` y `git diff --stat HEAD..origin/feat/order-print-preview`. Compara también `compose.low-resource.yaml` con el destino. `git fetch` no modifica el árbol de trabajo.
4. **Incorpora sin perder ajustes.** `git merge --ff-only origin/feat/order-print-preview` puede abortar si `compose.low-resource.yaml` tiene cambios locales. No uses `reset --hard`. Guarda `cp compose.low-resource.yaml "$BACKUP/compose.low-resource.yaml"` y `git diff -- compose.low-resource.yaml > "$BACKUP/compose.local.patch"` en un directorio protegido. Traslada cada ajuste particular a un override local según la sección siguiente. Solo después de verificar esa copia y el override, devuelve **ese archivo versionado** a HEAD con `git restore --source=HEAD -- compose.low-resource.yaml` y comprueba que la configuración efectiva conserva los ajustes; entonces repite el avance rápido. Si quedan otros cambios, resuélvelos explícitamente o guárdalos en un stash identificado y aplica el stash **sin borrarlo** después del avance. Si aparece un conflicto, compara el archivo nuevo, el parche y el override, resuélvelo manualmente y conserva la copia hasta verificar la aplicación. No mezcles ramas con un merge automático si el árbol aún contiene cambios sin evaluar.
5. **Construye desde el commit elegido.** Comprueba `git status --short` y el commit. Si el árbol contiene cambios de código sin commit, no anuncies su HEAD como commit de construcción. Con un checkout revisado, ejecuta:

   ```sh
   BUILD_COMMIT="$(git rev-parse HEAD)" BUILD_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)" scripts/low-resource-compose.sh build app
   ```

6. **Recrea solo `app`.** `scripts/low-resource-compose.sh up -d --no-deps --force-recreate app`. No uses `down -v`, ni recrees `db` o `https_proxy` como parte de una actualización de aplicación. `app.start` aplica Alembic antes de servir tráfico.
7. **Verifica cuatro capas distintas.** `git rev-parse HEAD` describe el código local; la etiqueta de imagen puede apuntar a una imagen nueva; el contenedor puede seguir ejecutando otra; `/api/version` describe el proceso que responde. Ejecuta `scripts/diagnose-deployment.sh`, `scripts/low-resource-compose.sh ps` y `scripts/low-resource-compose.sh logs --tail=100 app`. Comprueba salud, `product_version`, `commit`, `build_date`, y que el ID de imagen disponible coincide con el ejecutado. El campo legado `build` no identifica el commit.
8. **Comprueba el acceso.** Abre la URL HTTPS local habitual y, por separado, la ruta aprobada por Tailscale; comprueba inicio de sesión, una solicitud y una OP de prueba **sin eliminar ni modificar registros reales**. Si solo falla Tailscale, revisa `tailscale status`, nombre/IP de tailnet, ruta y certificado; si falla localmente también, revisa contenedor, Caddy, healthcheck y logs. No cambies rutas, puertos o certificados como parte de este diagnóstico.

### Ajustes locales de Compose sin conflictos futuros

El wrapper usa solo `compose.low-resource.yaml` por defecto, igual que antes. Opcionalmente acepta `LOW_RESOURCE_OVERRIDE_FILE` desde el entorno de la orden o desde `.runtime/low-resource/.env`; la variable de la orden tiene prioridad. Añade el override **después** del archivo base, de modo que sus claves prevalecen según las reglas de Compose. Un archivo ausente produce error antes de invocar Docker. No se crean puertos ni volúmenes nuevos automáticamente.

Para migrar manualmente ajustes de un `compose.low-resource.yaml` modificado, compara el archivo con Git, crea un YAML local bajo `.runtime/low-resource/` que contenga solo las diferencias necesarias, añade su ruta absoluta como `LOW_RESOURCE_OVERRIDE_FILE=...` al `.env` local y prueba `scripts/low-resource-compose.sh config --quiet`. Revisa la configuración efectiva **sin compartir su salida completa**: Compose puede incluir secretos. Luego retira del archivo versionado únicamente los ajustes que ya verificaste en el override, conserva la copia y vuelve a comprobar `git status`. No uses un override para cambiar a ciegas montajes, puertos o límites de recursos.

## Respaldo y recuperación

SQL y adjuntos son respaldos diferentes; guarda también `.runtime/low-resource/.env` con permisos restrictivos y copias externas al disco del servidor. Usa el wrapper para entrar a `db`; las contraseñas vienen de su entorno y no aparecen en el comando. En el contenedor, usa MySQL por TCP (`--protocol=TCP -h 127.0.0.1`) si la ruta de socket no corresponde. `mysqldump --routines --events --triggers` requiere permisos para leer y restaurar esos objetos; la cuenta root del contenedor normalmente los tiene. Si se usa otra cuenta, verifica sus privilegios antes del respaldo.

Ejemplo en Bash desde `/opt/comgraf-beta/lite`; sustituye las dos rutas de ejemplo después de comprobar en privado el `APP_DATA_DIR` de `.runtime/low-resource/.env`. El directorio de destino debe estar en otro disco protegido y tener espacio suficiente:

```bash
set -e
set -o pipefail
BACKUP=/ruta/protegida/comgraf-$(date +%Y%m%d-%H%M%S)
APP_DATA_DIR=/ruta/local/configurada/para/la/aplicacion
mkdir -m 700 "$BACKUP"
scripts/low-resource-compose.sh stop app
if ! scripts/low-resource-compose.sh exec -T db sh -ec 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump --protocol=TCP -h 127.0.0.1 -uroot --single-transaction --quick --no-tablespaces --routines --events --triggers --hex-blob --databases "$MYSQL_DATABASE"' | gzip -1 > "$BACKUP/mysql.sql.gz.part"; then
  echo 'Falló mysqldump; no continúes la actualización' >&2
  exit 1
fi
gzip -t "$BACKUP/mysql.sql.gz.part" && test -s "$BACKUP/mysql.sql.gz.part" && gzip -dc "$BACKUP/mysql.sql.gz.part" | awk '/^CREATE TABLE/{found=1} END{exit !found}'
mv "$BACKUP/mysql.sql.gz.part" "$BACKUP/mysql.sql.gz"
tar -C "$APP_DATA_DIR" -czf "$BACKUP/files.tar.gz.part" uploads mail-secrets
tar -tzf "$BACKUP/files.tar.gz.part" >/dev/null && mv "$BACKUP/files.tar.gz.part" "$BACKUP/files.tar.gz"
cp .runtime/low-resource/.env "$BACKUP/runtime.env"
chmod 600 "$BACKUP/runtime.env"
scripts/low-resource-compose.sh start app
```

Si cualquier verificación falla, **no continúes la actualización** ni marques el respaldo como completo; revisa el error y vuelve a iniciar la aplicación anterior cuando sea seguro. `pipefail` permite detectar un fallo de `mysqldump` aunque `gzip` termine bien. La mera existencia del archivo no valida el respaldo. SQL y archivos se verifican por separado. No almacenes SQL ni secretos en un medio sin control de acceso.

Prueba periódicamente una **restauración en otro host o proyecto aislado**: crea volúmenes y credenciales de prueba independientes, importa `mysql.sql.gz` allí mediante `gzip -dc ... | mysql --protocol=TCP ...`, restaura `files.tar.gz` en sus rutas de prueba y comprueba clientes, solicitudes, adjuntos, revisión Alembic y arranque de la misma imagen. El dump usa `--databases`, por lo que contiene el nombre de la base original: **no** lo importes en el servidor real para un ensayo. Volver a una imagen anterior **no revierte migraciones**; antes de cualquier reversión comprueba compatibilidad del esquema y conserva un respaldo conjunto de SQL y archivos previo a la actualización.

## Diagnóstico seguro

`scripts/diagnose-deployment.sh` muestra rama, commit, existencia de cambios locales, estado de contenedores, salud, IDs de imagen y versión servida. No imprime contenido de `.env`, cookies ni tokens. Si Docker o el entorno low-resource faltan, informa la ausencia y termina sin modificar nada. Para recursos usa `docker stats --no-stream` o `scripts/low-resource-compose.sh stats --no-stream`; para errores usa logs acotados y revisa que no contengan datos sensibles antes de compartirlos. Se pueden compartir rama, commit, IDs de imagen, salud, versión y errores redactados. No compartas `docker compose config` completo, dumps, `.env`, cabeceras de sesión ni trazas con datos de clientes.
