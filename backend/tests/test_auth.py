"""Login and role checks, with a mocked database."""
import importlib
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture
def app_module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    module = importlib.import_module('app')
    auth = importlib.import_module('auth')

    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(module, 'get_connection', lambda: connection)
    monkeypatch.setattr(auth, 'get_connection', lambda: connection)
    return module, cursor


def client_as(module, role):
    client = module.app.test_client()
    with client.session_transaction() as session:
        session['user'] = {'id': 1, 'username': role, 'role': role}
    return client


@pytest.mark.parametrize('method, path', [
    ('get', '/api/orders'),
    ('get', '/api/machines'),
    ('get', '/api/processing-times'),
    ('get', '/api/me'),
    ('post', '/api/orders'),
    ('put', '/api/machines/1'),
    ('put', '/api/processing-times'),
    ('post', '/api/optimize'),
])
def test_api_requires_login(app_module, method, path):
    module, _ = app_module
    response = getattr(module.app.test_client(), method)(path, json={})
    assert response.status_code == 401
    assert response.json == {'message': 'Authentication required.'}


@pytest.mark.parametrize('path', ['/', '/planner.html', '/app.js'])
def test_pages_redirect_to_login(app_module, path):
    module, _ = app_module
    response = module.app.test_client().get(path)
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/login.html')


def test_login_page_is_public(app_module):
    module, _ = app_module
    assert module.app.test_client().get('/login.html').status_code == 200


def test_health_is_public(app_module):
    module, _ = app_module
    assert module.app.test_client().get('/api/health').status_code == 200


def test_login_success_sets_session(app_module):
    module, cursor = app_module
    cursor.fetchone.return_value = (1, 'planner', generate_password_hash('secret-pass'), 'planner')
    client = module.app.test_client()

    response = client.post('/api/login', json={'username': ' planner ', 'password': 'secret-pass'})

    assert response.status_code == 200
    assert response.json == {'username': 'planner', 'role': 'planner'}
    assert client.get('/api/me').json == {'username': 'planner', 'role': 'planner'}


@pytest.mark.parametrize('row', [None, (1, 'planner', generate_password_hash('other-pass'), 'planner')])
def test_login_wrong_credentials(app_module, row):
    module, cursor = app_module
    cursor.fetchone.return_value = row
    response = module.app.test_client().post(
        '/api/login', json={'username': 'planner', 'password': 'secret-pass'})
    assert response.status_code == 401
    assert response.json == {'message': 'Invalid username or password.'}


@pytest.mark.parametrize('body', [None, [], {}, {'username': 'a'}, {'username': '', 'password': 'x'},
                                  {'username': 'a', 'password': 5}])
def test_login_invalid_body(app_module, body):
    module, _ = app_module
    response = module.app.test_client().post('/api/login', json=body)
    assert response.status_code == 400


def test_logout_clears_session(app_module):
    module, _ = app_module
    client = client_as(module, 'planner')
    assert client.post('/api/logout').status_code == 204
    assert client.get('/api/me').status_code == 401


@pytest.mark.parametrize('method, path', [
    ('post', '/api/orders'),
    ('put', '/api/orders/1'),
    ('post', '/api/machines'),
    ('put', '/api/machines/1'),
    ('put', '/api/processing-times'),
])
def test_viewer_cannot_change_data(app_module, method, path):
    module, cursor = app_module
    response = getattr(client_as(module, 'viewer'), method)(path, json={'name': 'Valid name'})
    assert response.status_code == 403
    cursor.execute.assert_not_called()


def test_viewer_can_read(app_module):
    module, cursor = app_module
    cursor.fetchall.return_value = []
    response = client_as(module, 'viewer').get('/api/orders')
    assert response.status_code == 200
    assert response.json == []


def test_viewer_can_optimize(app_module):
    module, _ = app_module
    # Invalid body: reaching validation (400) shows the role check let the request through.
    response = client_as(module, 'viewer').post('/api/optimize', json={})
    assert response.status_code == 400


def test_planner_can_change_data(app_module):
    module, cursor = app_module
    cursor.fetchone.return_value = (5, 'Order', 1.5)
    response = client_as(module, 'planner').post(
        '/api/orders', json={'name': 'Order', 'profitPerUnit': 1.5})
    assert response.status_code == 201
