from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app


HEADERS = {'X-Comgraf-Request': '1', 'X-Comgraf-Contract': '5', 'X-Comgraf-Build': '1.6.0'}


def test_initial_admin_setup_creates_admin_session_once(empty_database):
    with TestClient(app, base_url='https://testserver', headers=HEADERS) as client:
        assert client.get('/api/auth/setup-status').json() == {'required': True}

        invalid = client.post('/api/auth/setup', json={
            'name': 'Administración', 'username': 'admin-inicial',
            'password': 'clave-segura-2026', 'password_confirmation': 'otra-clave-2026',
        })
        assert invalid.status_code == 422
        assert client.get('/api/auth/setup-status').json() == {'required': True}

        created = client.post('/api/auth/setup', json={
            'name': 'Administración', 'username': 'admin-inicial',
            'password': 'clave-segura-2026', 'password_confirmation': 'clave-segura-2026',
        })
        assert created.status_code == 201, created.text
        assert created.json()['roles'] == ['Administrador']
        assert created.headers.get('set-cookie', '').startswith('comgraf_session=')
        assert client.get('/api/auth/me').json()['username'] == 'admin-inicial'
        assert client.get('/api/auth/setup-status').json() == {'required': False}

        repeated = client.post('/api/auth/setup', json={
            'name': 'Otra cuenta', 'username': 'segundo-admin',
            'password': 'otra-clave-segura', 'password_confirmation': 'otra-clave-segura',
        })
        assert repeated.status_code == 409


def test_initial_admin_setup_requires_request_marker(empty_database):
    with TestClient(app) as client:
        response = client.post('/api/auth/setup', json={
            'name': 'Administración', 'username': 'admin-inicial',
            'password': 'clave-segura-2026', 'password_confirmation': 'clave-segura-2026',
        })
    assert response.status_code == 403


def test_concurrent_initial_admin_requests_create_only_one_account(empty_database):
    payloads = [
        {'name': 'Administración A', 'username': 'admin-inicial-a',
         'password': 'clave-segura-2026', 'password_confirmation': 'clave-segura-2026'},
        {'name': 'Administración B', 'username': 'admin-inicial-b',
         'password': 'clave-segura-2026', 'password_confirmation': 'clave-segura-2026'},
    ]

    def create(payload):
        with TestClient(app, base_url='https://testserver', headers=HEADERS) as client:
            return client.post('/api/auth/setup', json=payload)

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(create, payloads))
    assert sorted(response.status_code for response in responses) == [201, 409]
