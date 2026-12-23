"""Replay a review just before midnight on each approval day."""

from zipfile import ZipFile

import numpy as np
import pandas as pd

from delivery import flags
from prepare import ZIP


def carrier_times(orders, archive=ZIP):
    """Look up the handoff for each completed order without changing its rank."""
    column = "order_delivered_carrier_date"
    with ZipFile(archive) as z, z.open("olist_orders_dataset.csv") as source:
        times = pd.read_csv(
            source, usecols=["order_id", column], parse_dates=[column]
        ).set_index("order_id", verify_integrity=True)[column]
    if not orders.order_id.is_unique:
        raise ValueError("Expected one row per order")
    return orders.order_id.map(times)


def dispatch_flags(approved, handoff, risk):
    """Use the original daily capacity. Fill it in risk order while stock is still on site."""
    if not approved.index.equals(handoff.index):
        raise ValueError("Handoffs must be in approval row order")
    if handoff.isna().any() or approved.isna().any() or (handoff < approved).any():
        raise ValueError("This replay needs a valid timeline for each completed order")
    scores = np.asarray(risk, dtype=float)
    if scores.shape != (len(approved),) or not np.isfinite(scores).all():
        raise ValueError("Expected one finite risk score per order")

    day = approved.dt.normalize()
    # A handoff stamped exactly at midnight belongs to the next day.
    shipped = handoff < day + pd.Timedelta(days=1)
    limit = np.ceil(day.groupby(day).transform("size") * 0.1)
    # The SQL query orders ties by approval time and then order ID.
    ranked = pd.Series(scores, index=approved.index).mask(shipped)
    rank = ranked.groupby(day).rank(method="first", ascending=False)
    return shipped, rank <= limit


def replay(orders, handoff, risk):
    """Count late deliveries only after both sets of reviews have been chosen."""
    shipped, selected = dispatch_flags(orders.approved, handoff, risk)
    original = flags(orders.approved.dt.date, np.asarray(risk)).to_numpy()
    return {
        "orders": len(orders),
        "already_shipped": int(shipped.sum()),
        "slots": int(original.sum()),
        "original_found": int(orders.loc[original, "late"].sum()),
        "shipped_in_original": int((shipped & original).sum()),
        "late_shipped_in_original": int(orders.loc[shipped & original, "late"].sum()),
        "reviews": int(selected.sum()),
        "found": int(orders.loc[selected, "late"].sum()),
    }
