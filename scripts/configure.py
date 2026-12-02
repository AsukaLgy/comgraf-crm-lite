"""Create production Compose secrets once. Never overwrite an installation."""
import argparse
from ipaddress import IPv4Address
from pathlib import Path
import re
import secrets

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--host', default='localhost', help='IP o nombre que usarán los navegadores')
parser.add_argument('--bind', default='127.0.0.1', help='IP local donde publicar HTTPS/HTTP')
args = parser.parse_args()

if not re.fullmatch(r'[A-Za-z0-9.-]+', args.host) or args.host.startswith('-'):
    parser.error('--host debe ser un nombre DNS o una dirección IPv4 sin puerto')
try:
    IPv4Address(args.bind)
except ValueError:
    parser.error('--bind debe ser una dirección IPv4, por ejemplo 127.0.0.1 o 0.0.0.0')

target = root / '.env'
if target.exists():
    raise SystemExit('.env ya existe; no se modificó. Conserva la configuración de la instalación.')

text = (root / '.env.example').read_text(encoding='utf-8')
text = text.replace('MYSQL_PASSWORD=\n', f'MYSQL_PASSWORD={secrets.token_urlsafe(36)}\n')
text = text.replace('MYSQL_ROOT_PASSWORD=\n', f'MYSQL_ROOT_PASSWORD={secrets.token_urlsafe(36)}\n')
text = text.replace('HTTPS_HOST=localhost', f'HTTPS_HOST={args.host}')
text = text.replace('HTTPS_BIND=127.0.0.1', f'HTTPS_BIND={args.bind}')
text = text.replace('HTTP_BIND=127.0.0.1', f'HTTP_BIND={args.bind}')
text = text.replace('TLS_CERT_PATH=', f'TLS_CERT_PATH={root}/.runtime/camera-https/server/comgraf.pem')
text = text.replace('TLS_KEY_PATH=', f'TLS_KEY_PATH={root}/.runtime/camera-https/server/comgraf-key.pem')
target.write_text(text, encoding='utf-8')
target.chmod(0o600)
print('.env creado con contraseñas aleatorias y permisos privados. No compartir ni versionar.')
