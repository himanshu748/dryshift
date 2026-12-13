"""Run inside IRIS. Project the contest columns used by DryShift onto SCO."""

import csv
import io
import zipfile
from collections import defaultdict
import iris

# The ZIP retains the original headers and license. Map by header, never by position.
TABLES = {
    "locations": (
        "Location",
        "ID:uid Name:name Type:type City:city State:stateProvince Coordinates:coordinates",
    ),
    "products": ("Product", "ID:uid Name:name Type:type Category:productCategory"),
    "suppliers": ("Supplier", "ID:uid Name:name PrimaryLocation:primaryLocationId"),
    "productInventory": (
        "ProductInventory",
        "id:uid LocationId:siteLocationId ProductId:productId Quantity:quantity UoM:quantityUom ExpirationDate:expirationDate",
    ),
    "purchaseOrders": (
        "PurchaseOrder",
        "ID:uid SupplierId:supplierId Status:orderStatus RequestedDeliveryDate:requestedDeliveryDate ShipTo:shipToLocationId",
    ),
    "purchaseOrderLines": (
        "PurchaseOrderLine",
        "ID:uid OrderId:purchaseOrderId ProductId:productId Quantity:quantity Value:value lineNumber:lineNumber",
    ),
    "supplyShipments": (
        "SupplyShipment",
        "ID:uid SupplierId:supplierId Status:status DeliveryDate:deliveredDateTime",
    ),
    "supplyShipmentLines": (
        "SupplyShipmentLine",
        "ID:uid lineNumber:lineNumber ShipmentId:supplyShipmentId OrderLineId:purchaseOrderLineId OrderId:purchaseOrderId Quantity:quantityShipped ProductId:productId",
    ),
}


def ingest(bundle, name, table, mapping):
    fields = [pair.split(":") for pair in mapping.split()]
    statements = {}
    with bundle.open(name + ".csv") as stream:
        records = list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")))
    for row in records:
        present = [(column, row[key]) for key, column in fields if row[key]]
        columns = ", ".join(f'"{column}"' for column, _ in present)
        if columns not in statements:
            params = ", ".join("?" for _ in present)
            statements[columns] = iris.sql.prepare(
                f"INSERT INTO SC_Data.{table} ({columns}) VALUES ({params})"
            )
        statements[columns].execute(*(value for _, value in present))
    count = next(iter(iris.sql.exec(f"SELECT COUNT(*) FROM SC_Data.{table}")))[0]
    if count != len(records):
        raise ValueError(f"{table} expected {len(records)} rows, got {count}")


def build_receipts():
    # Credit only the quantity of each PO line actually delivered by its order deadline.
    received = defaultdict(float)
    for line, quantity in iris.sql.exec(
        """
        SELECT l.purchaseOrderLineId, l.quantityShipped
        FROM SC_Data.SupplyShipmentLine l
        JOIN SC_Data.SupplyShipment s ON s.uid=l.supplyShipmentId
        JOIN SC_Data.PurchaseOrder p ON p.uid=l.purchaseOrderId
        WHERE s.status='Delivered' AND CAST(s.deliveredDateTime AS DATE)
            <= CAST(p.requestedDeliveryDate AS DATE)
    """
    ):
        received[line] += float(quantity)
    complete = defaultdict(list)
    for order, line, qty in iris.sql.exec(
        "SELECT purchaseOrderId, uid, quantity FROM SC_Data.PurchaseOrderLine"
    ):
        complete[order].append(received[line] >= float(qty))
    for order, vendor, due in iris.sql.exec(
        """
        SELECT uid, supplierId, requestedDeliveryDate FROM SC_Data.PurchaseOrder
        WHERE requestedDeliveryDate < '2026-12-12 00:00:00'
    """
    ):
        success = bool(complete[order]) and all(complete[order])
        iris.sql.exec(
            "INSERT INTO Dry.Receipt (Vendor, OrderUID, DueDate, InTime, Due) VALUES (?,?,?,?,1)",
            vendor,
            order,
            str(due)[:10],
            int(success),
        )


def install():
    with zipfile.ZipFile("/dryshift/data/crunchco.zip") as bundle:
        for name, (table, mapping) in TABLES.items():
            ingest(bundle, name, table, mapping)
    build_receipts()
