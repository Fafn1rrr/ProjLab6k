"""Flask API tests using a mocked database."""
import importlib
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def database_api(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    module = importlib.import_module('app')
    connection = MagicMock()
    db = connection.__enter__.return_value
    cursor = db.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(module, 'get_connection', lambda: connection)
    return module, cursor, db


def logged_in_client(module, role='planner'):
    client = module.app.test_client()
    with client.session_transaction() as session:
        session['user'] = {'id': 1, 'username': 'tester', 'role': role}
    return client


@pytest.fixture
def api(monkeypatch, database_api):
    module, cursor, db = database_api
    solver = MagicMock()
    monkeypatch.setattr(module, 'optimize', solver)
    return logged_in_client(module), cursor, solver, db


def valid_request():
    return {'startDate': '2026-12-07', 'endDate': '2026-12-08', 'orderIds': [1, 2]}


def set_valid_rows(cursor):
    cursor.fetchall.side_effect = [
        [(1, D('4.50'), 'Order A'), (2, D('5.00'), 'Order B')],
        [(7, D('480'), D('480'), D('60'), 'Printer')],
        [(1, 7, D('2')), (2, 7, D('3'))],
    ]


def test_optimize_with_real_solver(database_api):
    module, cursor, _ = database_api
    set_valid_rows(cursor)
    body = valid_request()

    response = logged_in_client(module).post('/api/optimize', json=body)

    assert response.status_code == 200
    assert response.json == {
        'status': 'optimal', 'startDate': body['startDate'], 'endDate': body['endDate'],
        'totalProfit': 2025.0,
        'items': [{'orderId': 1, 'orderName': 'Order A', 'quantity': 450, 'profit': 2025.0},
                  {'orderId': 2, 'orderName': 'Order B', 'quantity': 0, 'profit': 0.0}],
        'machines': [{'machineId': 7, 'machineName': 'Printer', 'used': 16.0,
                      'available': 16.0, 'remaining': 0.0, 'printingTime': 15.0,
                      'maintenanceCount': 1, 'maintenanceTime': 1.0,
                      'effectivePrintingTime': 15.0, 'utilizationPercent': 100.0}],
    }


def test_optimize_uses_inclusive_period_selected_orders_and_api_hours(api):
    client, cursor, solver, db = api
    set_valid_rows(cursor)
    solver.return_value = {
        'status': 'optimal', 'total_profit': 2025.0,
        'items': [{'order_id': 1, 'quantity': 450, 'profit': 2025.0},
                  {'order_id': 2, 'quantity': 0, 'profit': 0.0}],
        'machines': [{'machine_id': 7, 'available_time': 960,
                      'printing_time': 900, 'maintenance_count': 1,
                      'maintenance_time': 60, 'used_time': 960,
                      'remaining_time': 0, 'effective_printing_time': 900,
                      'utilization_percent': 100.0}],
    }
    body = valid_request()
    response = client.post('/api/optimize', json=body)
    assert response.status_code == 200
    solver.assert_called_once_with(
        [{'id': 1, 'profit_per_unit': D('4.50')}, {'id': 2, 'profit_per_unit': D('5.00')}],
        [{'id': 7, 'available_time': D('960'), 'continuous_printing_time': D('480'), 'maintenance_time': D('60')}],
        [{'order_id': 1, 'machine_id': 7, 'time': D('2')}, {'order_id': 2, 'machine_id': 7, 'time': D('3')}],
    )
    db.execute.assert_called_once_with('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
    assert response.json == {
        'status': 'optimal', 'startDate': body['startDate'], 'endDate': body['endDate'],
        'totalProfit': 2025.0,
        'items': [{'orderId': 1, 'orderName': 'Order A', 'quantity': 450, 'profit': 2025.0},
                  {'orderId': 2, 'orderName': 'Order B', 'quantity': 0, 'profit': 0.0}],
        'machines': [{'machineId': 7, 'machineName': 'Printer', 'used': 16.0,
                      'available': 16.0, 'remaining': 0.0, 'printingTime': 15.0,
                      'maintenanceCount': 1, 'maintenanceTime': 1.0,
                      'effectivePrintingTime': 15.0, 'utilizationPercent': 100.0}],
    }


def test_single_day_is_included(api):
    client, cursor, solver, _ = api
    set_valid_rows(cursor)
    solver.return_value = {'status': 'not_solved', 'message': 'Test'}
    body = valid_request()
    body['endDate'] = body['startDate']
    response = client.post('/api/optimize', json=body)
    assert response.status_code == 503
    assert solver.call_args.args[1][0]['available_time'] == D('480')


@pytest.mark.parametrize('body', [
    {}, [], {'orders': []},
    {**valid_request(), 'startDate': '2026-12-09'},
    {**valid_request(), 'startDate': '2026-02-30'},
    {**valid_request(), 'startDate': '20261207'},
    {**valid_request(), 'orderIds': []},
    {**valid_request(), 'orderIds': [1, 1]},
    {**valid_request(), 'orderIds': [True]},
    {**valid_request(), 'orderIds': ['1']},
    {**valid_request(), 'orderIds': [0]},
    {**valid_request(), 'orderIds': [2147483648]},
])
def test_invalid_request_rejected_before_database_or_solver(api, body):
    client, cursor, solver, db = api
    response = client.post('/api/optimize', json=body)
    assert response.status_code == 400
    assert response.json['status'] == 'invalid_input'
    assert set(response.json) == {'status', 'message'}
    db.execute.assert_not_called()
    cursor.execute.assert_not_called()
    solver.assert_not_called()


@pytest.mark.parametrize('rows', [
    [[], [], []],
    [[(1,D('4.5'),'Order A')], [], []],
    [[(1,D('4.5'),'Order A')], [(7,D('480'),D('0'),D('60'),'Printer')], [(1,7,D('2'))]],
    [[(1,D('4.5'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], []],
    [[(1,D('4.5'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], [(1,7,D('0'))]],
])
def test_invalid_database_data_does_not_call_solver(api, rows):
    client, cursor, solver, _ = api
    cursor.fetchall.side_effect = rows
    response = client.post('/api/optimize', json={**valid_request(), 'orderIds': [1]})
    assert response.status_code == 400
    assert response.json['status'] == 'invalid_input'
    solver.assert_not_called()


@pytest.mark.parametrize('status,code,expected', [
    ('infeasible',503,'solver_error'), ('invalid_input',400,'invalid_input'),
    ('unbounded',422,'unbounded'), ('solver_error',503,'solver_error'),
    ('not_solved',503,'not_solved'),
])
def test_solver_errors(api, status, code, expected):
    client, cursor, solver, _ = api
    set_valid_rows(cursor)
    solver.return_value = {'status': status, 'message': 'Test error'}
    response = client.post('/api/optimize', json=valid_request())
    assert response.status_code == code
    assert response.json == {'status': expected, 'message': 'Test error'}


def test_orders_create_update_and_get(api):
    client, cursor, _, _ = api
    cursor.fetchone.side_effect = [(1,'Order A',D('4.50')), (1,'Order A',D('5.50'))]
    cursor.fetchall.return_value = [(1,'Order A',D('5.50'))]
    created = client.post('/api/orders', json={'name':'Order A','profitPerUnit':4.5})
    assert created.status_code == 201
    assert created.json == {'id':1,'name':'Order A','profitPerUnit':4.5}
    assert cursor.execute.call_args.args[1] == ('Order A',D('4.50'))
    updated = client.put('/api/orders/1', json={'name':'Order A','profitPerUnit':5.5})
    assert updated.status_code == 200
    assert updated.json == {'id':1,'name':'Order A','profitPerUnit':5.5}
    assert cursor.execute.call_args.args[1] == ('Order A',D('5.50'),1)
    assert client.get('/api/orders').json == [updated.json]


@pytest.mark.parametrize('profit', [-1, True, '4.5', float('nan'), float('inf'), 100000000])
def test_orders_reject_invalid_profit(api, profit):
    client, cursor, _, _ = api
    response = client.post('/api/orders', json={'name':'Order A','profitPerUnit':profit})
    assert response.status_code == 400
    cursor.execute.assert_not_called()


def test_orders_update_missing_id(api):
    client, cursor, _, _ = api
    cursor.fetchone.return_value = None
    response = client.put('/api/orders/99', json={'name':'Order A','profitPerUnit':0})
    assert response.status_code == 404


def test_machine_minutes_and_optional_settings_on_update(api):
    client, cursor, _, _ = api
    body = {'name':'Printer','availableTimePerDay':12,'continuousPrintingTime':4,'maintenanceTime':1}
    cursor.fetchone.return_value = (7,'Printer',D('720'),D('240'),D('60'))
    created = client.post('/api/machines', json=body)
    assert created.status_code == 201
    assert created.json == {'id':7, **body}
    assert cursor.execute.call_args.args[1] == ('Printer',720,240,60)
    updated = client.put('/api/machines/7', json={'name':'Printer','availableTimePerDay':12})
    assert updated.status_code == 200
    assert updated.json == created.json
    assert cursor.execute.call_args.args[1] == ('Printer',720,None,None,7)
    cursor.fetchall.return_value = [cursor.fetchone.return_value]
    assert client.get('/api/machines').json == [updated.json]


@pytest.mark.parametrize('body', [
    {'name':'Printer','availableTimePerDay':0},
    {'name':'Printer','availableTimePerDay':25},
    {'name':'Printer','availableTimePerDay':8,'continuousPrintingTime':0},
    {'name':'Printer','availableTimePerDay':8,'maintenanceTime':-1},
    {'name':'Printer','availableTimePerDay':True},
])
def test_invalid_machine_parameters(api, body):
    client, cursor, _, _ = api
    assert client.post('/api/machines', json=body).status_code == 400
    cursor.execute.assert_not_called()


@pytest.mark.parametrize('hours,minutes', [(0.15,D('9.0000')), (0,D('0.0000'))])
def test_processing_time_round_trip(api, hours, minutes):
    client, cursor, _, _ = api
    cursor.fetchone.side_effect = [(1,), (1,), (minutes,)]
    cursor.fetchall.return_value = [(4,7,minutes)]
    body = {'orderId':4,'machineId':7,'time':hours}
    response = client.put('/api/processing-times', json=body)
    assert response.status_code == 200
    assert response.json == body
    assert cursor.execute.call_args.args[1] == (4,7,minutes)
    assert 'ON CONFLICT (order_id, machine_id)' in cursor.execute.call_args.args[0]
    assert client.get('/api/processing-times').json == [body]


@pytest.mark.parametrize('time', [-1, True, '0.15', float('nan'), float('inf')])
def test_invalid_processing_time(api, time):
    client, cursor, _, _ = api
    assert client.put('/api/processing-times', json={'orderId':4,'machineId':7,'time':time}).status_code == 400
    cursor.execute.assert_not_called()


@pytest.mark.parametrize('rows,message', [([None],'Order not found.'), ([(1,),None],'Machine not found.')])
def test_processing_time_missing_reference(api, rows, message):
    client, cursor, _, _ = api
    cursor.fetchone.side_effect = rows
    response = client.put('/api/processing-times', json={'orderId':4,'machineId':7,'time':0.15})
    assert response.status_code == 404
    assert response.json == {'message':message}
