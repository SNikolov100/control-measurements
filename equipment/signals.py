from functools import partial
from django.db import transaction
from django.dispatch import Signal
from customers.models import CustomerSite


site_ready_for_handover = Signal()

def notify_site_readiness_change(customer_site_id: int, *, was_ready: bool, is_ready: bool) -> None:

    if not was_ready and is_ready:
        transaction.on_commit(
            partial(site_ready_for_handover.send, sender=CustomerSite, customer_site_id=customer_site_id),
            robust=True,
        )