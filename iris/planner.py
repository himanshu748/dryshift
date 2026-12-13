"""DryShift's two-resource lot selection and FEFO lookup, run by Embedded Python."""

import csv
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

DATA = Path("/dryshift/data")
SITE = "LOC-WARE-001"


def read(name, key):
    with (DATA / name).open() as stream:
        return {row[key]: row for row in csv.DictReader(stream)}


def optimize(candidates, slots, minutes):
    """Each state contains the best value and lot IDs for that exact resource use."""
    best = {(0, 0): (0, ())}
    for lot in candidates:
        # Read a snapshot so a lot can enter the plan at most once.
        for (space, time), (value, ids) in list(best.items()):
            cost = (space + lot["slots"], time + lot["minutes"])
            if cost[0] > slots or cost[1] > minutes:
                continue
            score = value + lot["cents"]
            if cost not in best or score > best[cost][0]:
                best[cost] = (score, ids + (lot["id"],))
    cost = max(best, key=lambda key: (best[key][0], -key[1], -key[0]))
    return best[cost][1]


def eligible(lot, day):
    return lot["qty"] > 0 and date.fromisoformat(lot["expiry"]) > day + timedelta(
        days=21
    )


def inventory(sku):
    import iris

    query = """
        SELECT i.uid, i.productId, p.name, i.quantity, i.expirationDate
        FROM SC_Data.ProductInventory i
        JOIN SC_Data.Product p ON p.uid=i.productId
        WHERE i.siteLocationId=? AND i.quantity>0 AND i.expirationDate IS NOT NULL
    """
    params = [SITE]
    if sku:
        query += " AND i.productId=?"
        params.append(sku)
    rows = iris.sql.exec(query + " ORDER BY i.expirationDate, i.uid", *params)
    bins = read("bins.csv", "lot")
    return [
        dict(
            id=uid,
            sku=product,
            name=name,
            qty=int(qty),
            expiry=str(end)[:10],
            bin=bins[uid]["bin"],
        )
        for uid, product, name, qty, end in rows
    ]


def expiry_first(candidates, slots, minutes):
    """Comparison policy: walk the FEFO order, skipping whole lots that no longer fit."""
    ids = []
    for lot in candidates:
        if lot["slots"] <= slots and lot["minutes"] <= minutes:
            ids.append(lot["id"])
            slots -= lot["slots"]
            minutes -= lot["minutes"]
    return ids


def plan(lots, day, slots, minutes, peak):
    import iris

    racks = read("racks.csv", "rack")
    handling = read("handling.csv", "sku")
    prices = {
        sku: round(100 * Decimal(str(amount)) / Decimal(str(units)))
        for sku, amount, units in iris.sql.exec(
            """
                  SELECT productId, SUM("value"), SUM(quantity) FROM SC_Data.PurchaseOrderLine
                  GROUP BY productId HAVING SUM(quantity)>0
              """
        )
    }
    for lot in lots:
        rack = racks[lot["bin"][0]]
        rule = handling[lot["sku"]]
        capacity = int(rule["unitsPerSlot"])
        space = (lot["qty"] + capacity - 1) // capacity
        lot.update(
            slots=space,
            minutes=int(rack["travelMinutes"]) + 2 * space,
            cents=lot["qty"] * prices[lot["sku"]],
            limit=int(rule["limit"]),
            rh=max(0, peak - int(rack["buffer"])),
            eligible=eligible(lot, day),
        )
        lot["exposed"] = lot["eligible"] and lot["rh"] >= lot["limit"]
    candidates = [lot for lot in lots if lot["exposed"]]
    chosen = optimize(candidates, slots, minutes)
    return dict(
        lots=lots,
        selected=chosen,
        racks=racks,
        baseline=expiry_first(candidates, slots, minutes),
        day=day.isoformat(),
        slots=slots,
        minutes=minutes,
    )


def run(sku, day, slots, minutes, peak):
    ship = date.fromisoformat(day)
    lots = inventory(sku)
    if sku:
        pick = next((lot for lot in lots if eligible(lot, ship)), None)
        return dict(item=sku, day=day, site=SITE, lot=pick)
    if not 0 <= slots <= 40 or not 0 <= minutes <= 120:
        return {"error": "Invalid shift limits"}
    return plan(lots, ship, slots, minutes, peak)
