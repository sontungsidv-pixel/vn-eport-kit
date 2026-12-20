"""Single-order, in-memory workflow. Each advance performs at most one call."""

from dataclasses import replace
from threading import Lock

from .models import ContainerPlan, EirConfirmation, OrderQuote, OrderState, Stage
from .port_adapter import BasePortAdapter
from .qr_verify import verify_qr


class OrderMachine:
    def __init__(self, plan: ContainerPlan, port: BasePortAdapter):
        self._state = OrderState(plan)
        self._port = port
        self._lock = Lock()

    @property
    def state(self) -> OrderState:
        return self._state

    def _set(self, stage: Stage, **changes) -> None:
        self._state = replace(self.state, stage=stage, **changes)

    def advance(self) -> OrderState:
        with self._lock:
            try:
                self._step()
            except Exception:
                self._set(Stage.NEEDS_RECONCILE)
                raise
            return self.state

    def _step(self) -> None:
        s = self.state
        if s.stage == Stage.DRAFT:
            if not s.plan.booking.reference.strip() or not s.plan.container.strip():
                raise ValueError("Incomplete plan")
            quote = self._port.quote(s.plan)
            if (not isinstance(quote, OrderQuote) or quote.plan != s.plan
                    or type(quote.amount_vnd) is not int or quote.amount_vnd <= 0):
                raise ValueError("Invalid quote")
            self._set(Stage.QUOTED, quote=quote)

        elif s.stage == Stage.QUOTED:
            self._set(Stage.SUBMITTING)
            order_id = self._port.submit(s.quote)
            if not isinstance(order_id, str) or not order_id.strip():
                raise ValueError("Missing order confirmation")
            self._set(Stage.WAIT_PAYMENT, order_id=order_id)

        elif s.stage == Stage.WAIT_PAYMENT:
            self._set(Stage.QR_REQUESTING)
            qr = self._port.request_qr(s.order_id)
            if not verify_qr(qr, s.quote.amount_vnd, s.order_id):
                raise ValueError("QR verification failed")
            self._set(Stage.QR_READY, qr=qr)

        elif s.stage == Stage.QR_READY:
            payment = self._port.payment(s.order_id)
            if payment is None:
                return
            if payment != (s.order_id, s.quote.amount_vnd) or type(payment[1]) is not int:
                raise ValueError("Payment mismatch")
            self._set(Stage.PAID)

        elif s.stage == Stage.PAID:
            eir = self._port.eir(s.order_id)
            if eir is None:
                return
            if (not isinstance(eir, EirConfirmation) or eir.plan != s.plan
                    or eir.order_id != s.order_id or not eir.receipt_id.strip()):
                raise ValueError("EIR mismatch")
            self._set(Stage.EIR_CREATED, eir=eir)

        elif s.stage in (Stage.SUBMITTING, Stage.QR_REQUESTING):
            self._set(Stage.NEEDS_RECONCILE)
