from zipfile import ZipFile

import pandas as pd
import pytest

from delivery import FEATURES
from dispatch import carrier_times, dispatch_flags, replay


def test_replaces_handed_over_orders_and_preserves_tie_order():
    approved = pd.Series(pd.to_datetime(["2018-07-01 06:00"] * 11), index=range(40, 51))
    handoff = approved.dt.normalize() + pd.Timedelta(days=1)
    handoff.iloc[0] -= pd.Timedelta(seconds=1)
    scores = [9] + [4] * 10
    shipped, picked = dispatch_flags(approved, handoff, scores)
    assert shipped[shipped].index.tolist() == [40]
    assert picked[picked].index.tolist() == [41, 42]

    # A later handoff cannot change which orders were waiting that evening.
    handoff.iloc[2] += pd.Timedelta(days=4)
    assert dispatch_flags(approved, handoff, scores)[1].equals(picked)


def test_no_spill_to_the_next_day():
    approved = pd.to_datetime(["2018-07-01", "2018-07-02", "2018-07-02"])
    orders = pd.DataFrame({"approved": approved, "late": [1, 0, 1]}, index=[3, 9, 12])
    handoff = orders.approved + pd.to_timedelta([1, 48, 48], unit="h")
    result = replay(orders, handoff, [8, 5, 9])
    assert result["slots"] == 2
    assert result["reviews"] == 1
    assert result["original_found"] == 2
    assert result["shipped_in_original"] == result["late_shipped_in_original"] == 1
    assert result["found"] == 1


def test_handoff_lookup_follows_order_ids(tmp_path):
    path = tmp_path / "orders.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "olist_orders_dataset.csv",
            "order_id,order_delivered_carrier_date\nb,2018-07-03\na,2018-07-02\n",
        )
    orders = pd.DataFrame({"order_id": ["a", "b"]}, index=[34, 99])
    handoff = carrier_times(orders, path)
    assert handoff.index.equals(orders.index)
    assert handoff.dt.day.tolist() == [2, 3]
    assert "order_delivered_carrier_date" not in FEATURES


def test_rejects_unknown_or_impossible_handoffs():
    approved = pd.Series(pd.to_datetime(["2018-07-02"]))
    for time in [None, "2018-07-01"]:
        with pytest.raises(ValueError, match="valid timeline"):
            dispatch_flags(approved, pd.Series(pd.to_datetime([time])), [0.7])


def test_saved_replay_matches_the_original_benchmark():
    before = pd.read_csv("reports/test.csv", index_col="model")
    after = pd.read_csv("reports/dispatch.csv", index_col="model")
    assert after.index.equals(before.index)
    assert after.orders.equals(before.orders)
    assert after.slots.equals(before.alerts)
    assert after.original_found.equals(before.found)
    assert (after.reviews <= after.slots).all()
    assert (after.reviews <= after.orders - after.already_shipped).all()
    assert after.reviews.nunique() == 1
    assert (after.found <= after.reviews).all()
