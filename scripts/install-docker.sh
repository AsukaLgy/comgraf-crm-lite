#!/usr/bin/env bash
set -euo pipefail
usage() {
  cat <<'EOF'
Instalación inicial de COMGRAF para Docker Compose o Portainer.
Uso: scripts/install-docker.sh --host HOST [--bind IP] [--portainer]
  --host HOST  Nombre DNS o IP que usarán los navegadores (obligatorio)
  --bind IP    IP local para publicar HTTPS/HTTP; 127.0.0.1 por defecto,
               usa 0.0.0.0 para acceso LAN
  --portainer  Prepara .env y certificado; no ejecuta Docker Compose
EOF
}
host=''
bind='127.0.0.1'
portainer=false
while (($#)); do
  case "$1" in
    --host) (($# >= 2)) || { usage >&2; exit 2; }; host="$2"; shift 2 ;;
    --bind) (($# >= 2)) || { usage >&2; exit 2; }; bind="$2"; shift 2 ;;
    --portainer) portainer=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
[[ -n "$host" ]] || { usage >&2; exit 2; }
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
if [[ "$portainer" != true ]]; then
  command -v docker >/dev/null || { echo 'Instala Docker Engine y el plugin Docker Compose v2 antes de continuar.' >&2; exit 1; }
  docker compose version >/dev/null
  docker info >/dev/null
  for volume in comgraf_mysql_data comgraf_uploads comgraf_mail_secrets; do
    if docker volume inspect "$volume" >/dev/null 2>&1; then
      echo "Ya existe el volumen $volume; se detuvo para proteger una instalación o sus datos." >&2
      exit 1
    fi
  done
fi
command -v python3 >/dev/null || { echo 'Se requiere Python 3 para preparar los secretos.' >&2; exit 1; }
command -v mkcert >/dev/null || { echo 'Se requiere mkcert para crear el certificado HTTPS local.' >&2; exit 1; }
python3 scripts/configure.py --host "$host" --bind "$bind"
scripts/setup-https.sh "$host"
if [[ "$portainer" == true ]]; then
  cat <<'EOF'

Preparación terminada. En Portainer:
1. Crea un Stack desde este repositorio Git y selecciona compose.yaml.
2. Agrega las variables de .env como variables del Stack. No subas .env al repositorio.
3. Confirma que TLS_CERT_PATH y TLS_KEY_PATH apunten a los archivos que generó mkcert
   en el host Docker, y que los puertos HTTPS/HTTP estén disponibles.
4. Despliega el Stack. Los volúmenes mysql_data, uploads y mail_secrets son persistentes.
5. Abre el CRM y crea el primer administrador desde el panel; usa la terminal solo como recuperación según docs/INSTALACION.md.
EOF
  exit 0
fi
test -s .runtime/camera-https/server/comgraf.pem
test -s .runtime/camera-https/server/comgraf-key.pem
docker compose config --quiet
docker compose up -d --build
cat <<'EOF'

Instalación iniciada. Espera a que los servicios estén saludables y crea el primer
administrador siguiendo docs/INSTALACION.md. No se creó una cuenta ni contraseña por
defecto.
EOF
