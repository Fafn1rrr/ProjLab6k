"""Tests for the database adapter and response formatting (no database or solver)."""
import sys
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from optimization_service import format_optimization_result, load_optimizer_input


@pytest.fixture
def db():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    return connection, cursor


def test_adapter_selects_orders_and_scales_only_daily_availability(db):
    connection, cursor = db
    cursor.fetchall.side_effect = [
        [(2, D('4.50'), 'Order A')],
        [(7, D('480'), D('480'), D('60'), 'Printer'),
         (8, D('240'), D('480'), D('0'), 'Cutter')],
        [(2, 7, D('2.0000')), (2, 8, D('0.0000'))],
    ]
    data = load_optimizer_input(connection, [2], 5)
    assert cursor.execute.call_count == 3
    calls = cursor.execute.call_args_list
    assert 'WHERE id = ANY(%s)' in calls[0].args[0]
    assert calls[0].args[1] == ([2],)
    assert 'available_time_per_day' in calls[1].args[0]
    assert 'WHERE order_id = ANY(%s)' in calls[2].args[0]
    assert calls[2].args[1] == ([2],)
    assert data == {
        'orders': [{'id': 2, 'profit_per_unit': D('4.50')}],
        'machines': [
            {'id': 7, 'available_time': D('2400'),
             'continuous_printing_time': D('480'), 'maintenance_time': D('60')},
            {'id': 8, 'available_time': D('1200'),
             'continuous_printing_time': D('480'), 'maintenance_time': D('0')},
        ],
        'processing_times': [
            {'order_id': 2, 'machine_id': 7, 'time': D('2')},
            {'order_id': 2, 'machine_id': 8, 'time': D('0')},
        ],
        'order_names': {2: 'Order A'},
        'machine_names': {7: 'Printer', 8: 'Cutter'},
    }


@pytest.mark.parametrize('orders,machines,times,message', [
    ([], [(7,D('480'),D('480'),D('60'),'Printer')], [], 'do not exist'),
    ([(2,D('4.50'),'Order A')], [], [], 'At least one machine'),
    ([(2,D('4.50'),'Order A')], [(7,D('480'),D('0'),D('60'),'Printer')], [(2,7,D('2'))], 'positive continuous printing limit'),
    ([(2,D('4.50'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], [], 'Missing processing time'),
    ([(2,D('4.50'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], [(2,7,D('0'))], 'positive processing time'),
    ([(2,D('4.50'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], [(2,7,D('-1'))], 'Invalid processing time'),
    ([(2,D('NaN'),'Order A')], [(7,D('480'),D('480'),D('60'),'Printer')], [(2,7,D('2'))], 'invalid profit'),
    ([(2,D('4.50'),'Order A')], [(7,D('1441'),D('480'),D('60'),'Printer')], [(2,7,D('2'))], 'invalid time settings'),
])
def test_adapter_rejects_invalid_database_data(db, orders, machines, times, message):
    connection, cursor = db
    cursor.fetchall.side_effect = [orders, machines, times]
    with pytest.raises(ValueError, match=message):
        load_optimizer_input(connection, [2], 5)


def test_format_optimal_result_in_hours_including_zero_quantity():
    plan = {
        'status': 'optimal', 'total_profit': 2025.0,
        'items': [{'order_id': 1, 'quantity': 450, 'profit': 2025.0},
                  {'order_id': 2, 'quantity': 0, 'profit': 0.0}],
        'machines': [{'machine_id': 7, 'available_time': 960,
                      'printing_time': 900, 'maintenance_count': 1,
                      'maintenance_time': 60, 'used_time': 960,
                      'remaining_time': 0, 'effective_printing_time': 900,
                      'utilization_percent': 100.0}],
    }
    data = {'order_names': {1: 'Order A', 2: 'Order B'}, 'machine_names': {7: 'Printer'}}
    response, code = format_optimization_result(plan, data)
    assert code == 200
    assert response == {
        'status': 'optimal', 'totalProfit': 2025.0,
        'items': [{'orderId': 1, 'orderName': 'Order A', 'quantity': 450, 'profit': 2025.0},
                  {'orderId': 2, 'orderName': 'Order B', 'quantity': 0, 'profit': 0.0}],
        'machines': [{'machineId': 7, 'machineName': 'Printer',
                      'used': 16.0, 'available': 16.0, 'remaining': 0.0,
                      'printingTime': 15.0, 'maintenanceCount': 1,
                      'maintenanceTime': 1.0, 'effectivePrintingTime': 15.0,
                      'utilizationPercent': 100.0}],
    }


@pytest.mark.parametrize('status,expected_status,expected_code', [
    ('infeasible','solver_error',503), ('invalid_input','invalid_input',400),
    ('unbounded','unbounded',422), ('solver_error','solver_error',503),
    ('not_solved','not_solved',503),
])
def test_error_status_codes(status, expected_status, expected_code):
    response, code = format_optimization_result({'status': status, 'message': 'Example'}, {})
    assert code == expected_code
    assert response == {'status': expected_status, 'message': 'Example'}
