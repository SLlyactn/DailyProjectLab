from django.db import connection
from django.test.utils import CaptureQueriesContext

from .models import Order


def measure(size, *, join):
    orders = Order.objects.order_by("pk")
    if join:
        orders = orders.select_related("carrier")

    with CaptureQueriesContext(connection) as queries:
        rows = [(order.number, order.carrier.name) for order in orders[:size]]

    return rows, [query["sql"] for query in queries]
