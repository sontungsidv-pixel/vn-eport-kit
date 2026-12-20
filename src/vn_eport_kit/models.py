from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class BookingRecord:
    reference: str


@dataclass(frozen=True)
class ContainerPlan:
    booking: BookingRecord
    container: str


@dataclass(frozen=True)
class OrderQuote:
    plan: ContainerPlan
    amount_vnd: int


@dataclass(frozen=True)
class EirConfirmation:
    plan: ContainerPlan
    order_id: str
    receipt_id: str


class Stage(str, Enum):
    DRAFT = "DRAFT"
    QUOTED = "QUOTED"
    SUBMITTING = "SUBMITTING"
    WAIT_PAYMENT = "WAIT_PAYMENT"
    QR_REQUESTING = "QR_REQUESTING"
    QR_READY = "QR_READY"
    PAID = "PAID"
    EIR_CREATED = "EIR_CREATED"
    NEEDS_RECONCILE = "NEEDS_RECONCILE"


@dataclass(frozen=True)
class OrderState:
    plan: ContainerPlan
    stage: Stage = Stage.DRAFT
    quote: OrderQuote | None = None
    order_id: str | None = None
    qr: str | None = None
    eir: EirConfirmation | None = None
