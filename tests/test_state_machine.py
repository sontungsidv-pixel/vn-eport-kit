from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from vn_eport_kit.models import BookingRecord, ContainerPlan, EirConfirmation, Stage
from vn_eport_kit.port_adapter import MockPortAdapter
from vn_eport_kit.state_machine import OrderMachine


@pytest.fixture
def workflow():
    port = Mock(wraps=MockPortAdapter())
    plan = ContainerPlan(BookingRecord("DEMO-BOOKING"), "DEMO1234567")
    return OrderMachine(plan, port), port


def test_concurrent_calls(workflow):
    machine, port = workflow
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda _: machine.advance(), range(20)))
    assert machine.state.stage == Stage.EIR_CREATED
    port.submit.assert_called_once()
    port.request_qr.assert_called_once()


@pytest.mark.parametrize("method,steps,stage", [
    ("submit", 1, Stage.SUBMITTING),
    ("request_qr", 2, Stage.QR_REQUESTING),
])
def test_timeout_blocks_replay(workflow, method, steps, stage):
    machine, port = workflow
    for _ in range(steps):
        machine.advance()

    def timeout(_):
        assert machine.state.stage == stage
        raise TimeoutError

    call = getattr(port, method)
    call.side_effect = timeout
    with pytest.raises(TimeoutError):
        machine.advance()
    assert machine.advance().stage == Stage.NEEDS_RECONCILE
    call.assert_called_once()


@pytest.mark.parametrize("method,steps,response", [
    ("submit", 1, ""),
    ("request_qr", 2, "invalid"),
    ("payment", 3, ("DEMO1234567", 1)),
    ("eir", 4, EirConfirmation(ContainerPlan(BookingRecord("DEMO-OTHER"), "DEMO1234567"),
                               "DEMO1234567", "DEMO-EIR")),
])
def test_mismatch(workflow, method, steps, response):
    machine, port = workflow
    for _ in range(steps):
        machine.advance()
    call = getattr(port, method)
    call.return_value = response
    with pytest.raises(ValueError):
        machine.advance()
    assert machine.advance().stage == Stage.NEEDS_RECONCILE
    call.assert_called_once()


def test_pending_payment(workflow):
    machine, port = workflow
    port.payment.return_value = None
    assert machine.state.stage == Stage.DRAFT
    for stage in (Stage.QUOTED, Stage.WAIT_PAYMENT, Stage.QR_READY, Stage.QR_READY):
        assert machine.advance().stage == stage
    port.request_qr.assert_called_once()
    port.eir.assert_not_called()
