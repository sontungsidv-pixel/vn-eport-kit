from .invoice_split import split_by_weights
from .models import BookingRecord, ContainerPlan, Stage
from .port_adapter import MockPortAdapter
from .state_machine import OrderMachine


def main() -> None:
    plan = ContainerPlan(BookingRecord("DEMO-BOOKING"), "DEMO1234567")
    machine = OrderMachine(plan, MockPortAdapter())
    print(plan.container, machine.state.stage.value)
    for _ in range(5):
        state = machine.advance()
        print(state.stage.value)
    if state.stage != Stage.EIR_CREATED:
        raise RuntimeError("Incomplete mock workflow")
    total = state.quote.amount_vnd
    print(state.eir.receipt_id, total, "VND", split_by_weights(total, [2, 1]))


if __name__ == "__main__":
    main()
