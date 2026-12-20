from abc import ABC, abstractmethod

from .models import ContainerPlan, EirConfirmation, OrderQuote
from .qr_verify import crc16


class BasePortAdapter(ABC):
    @abstractmethod
    def quote(self, plan: ContainerPlan) -> OrderQuote: ...

    @abstractmethod
    def submit(self, quote: OrderQuote) -> str: ...

    @abstractmethod
    def request_qr(self, order_id: str) -> str: ...

    @abstractmethod
    def payment(self, order_id: str) -> tuple[str, int] | None: ...

    @abstractmethod
    def eir(self, order_id: str) -> EirConfirmation | None: ...


class MockPortAdapter(BasePortAdapter):
    """Single synthetic order with immediate simulated payment."""

    def quote(self, plan: ContainerPlan) -> OrderQuote:
        return OrderQuote(plan, 100001)

    def submit(self, quote: OrderQuote) -> str:
        self._quote = quote
        return "DEMO1234567"

    def request_qr(self, order_id: str) -> str:
        body = f"0002015303704540610000162150511{order_id}6304"
        return body + crc16(body)

    def payment(self, order_id: str) -> tuple[str, int]:
        return order_id, self._quote.amount_vnd

    def eir(self, order_id: str) -> EirConfirmation:
        return EirConfirmation(self._quote.plan, order_id, "DEMO-EIR")
