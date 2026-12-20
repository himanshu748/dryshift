"""Local-only facade. Only the documented DryShift routes are forwarded to IRIS."""

import base64
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import request, error, parse

AUTH = base64.b64encode(("DryDesk:" + os.environ["DRY_KEY"]).encode()).decode()
KPI = "/api/SC/scbi/v1/kpi/"
FORECAST = "https://api.weather.gov/gridpoints/CTP/109,38/forecast/hourly"
# Compose defaults; the single-container live demo (devcloud/) sets both.
SCO_URL = os.getenv("DRYSHIFT_SCO_URL", "http://sco:52773")
LISTEN_PORT = int(os.getenv("DRYSHIFT_LISTEN_PORT", "8094"))


def sco(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = request.Request(
        SCO_URL + path,
        data=data,
        headers={"Authorization": "Basic " + AUTH, "Content-Type": "application/json"},
    )
    with request.urlopen(req, timeout=45) as response:
        body = response.read()
        return json.loads(body) if body else {}


def bootstrap():
    definitions = sco(KPI + "definitions")
    # SCO returns a success message instead of an empty array on first install.
    if (
        isinstance(definitions, dict)
        and definitions.get("Message") == "No KPI definition found"
    ):
        definitions = []
    existing = {definition["name"] for definition in definitions}
    for name, label, base, cube, measure, dim, level in [
        (
            "DryOnTime",
            "Orders received in full by requested date (%)",
            "SupplyShipment",
            "DryDeliveries",
            "OnTime",
            "Vendor",
            "Code",
        ),
        (
            "DryPeakRH",
            "Peak outdoor humidity over 12 hours (%)",
            "Location",
            "DryForecast",
            "Peak",
            "Warehouse",
            "Site",
        ),
    ]:
        if name in existing:
            continue
        definition = dict(
            name=name,
            label=label,
            description=label,
            type="DeepSee",
            baseObject=base,
            status="Active",
            deepseeKpiSpec={
                "namespace": "SC",
                "cube": cube,
                "kpiMeasure": measure,
                "valueType": "raw",
                "kpiDimensions": [
                    {"name": dim, "cubeDimension": f"[{dim}].[H1].[{level}]"}
                ],
            },
        )
        if name == "DryPeakRH":
            definition.update(
                watchingThreshold=75, warningThreshold=85, defaultIssueSeverity=3
            )
        sco(KPI + "definitions", definition)
    previous = sco("/dryshift/weather")
    weather = sco("/dryshift/weather", previous or replay())
    for name in ["DryOnTime", "DryPeakRH"]:
        values = sco(KPI + "values/" + name)["values"]
        if not values or values[0]["value"] is None:
            raise RuntimeError(f"No data for {name}")
        if name == "DryPeakRH" and weather["peak"] != values[0]["value"]:
            raise RuntimeError("Weather service and SCO Peak KPI disagree")
        print(name, values[0]["value"])


def replay():
    return dict(
        json.loads(Path("data/monday.json").read_text()), mode="replay", source=FORECAST
    )


def live():
    req = request.Request(
        FORECAST, headers={"User-Agent": "DryShift github.com/himanshu748/dryshift"}
    )
    with request.urlopen(req, timeout=8) as response:
        props = json.load(response)["properties"]
    now = datetime.now(timezone.utc)
    hours = []
    for period in props["periods"]:
        start = datetime.fromisoformat(period["startTime"])
        if datetime.fromisoformat(period["endTime"]) <= now:
            continue
        rh = period["relativeHumidity"]["value"]
        if not isinstance(rh, (int, float)) or not 0 <= rh <= 100:
            raise ValueError("Missing RH")
        hours.append([start.isoformat(), round(rh)])
        if len(hours) == 12:
            break
    if len(hours) != 12:
        raise ValueError("Incomplete forecast")
    return dict(hours=hours, updated=props["updateTime"], mode="live", source=FORECAST)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if (
            self.path not in ("/api/weather/live", "/api/weather/replay")
            or self.headers.get("X-DryShift") != "1"
        ):
            return self.send(400, {"error": "Unknown weather source"})
        try:
            feed = live() if self.path.endswith("live") else replay()
        except (OSError, ValueError, KeyError, TypeError):
            return self.send(
                503, {"error": "NWS unavailable. The last forecast is still displayed."}
            )
        try:
            self.send(200, sco("/dryshift/weather", feed))
        except OSError:
            self.send(502, {"error": "Could not update the SCO weather issue."})

    def do_GET(self):
        url = parse.urlsplit(self.path)
        assets = {
            "/": ("index.html", "text/html"),
            "/style.css": ("style.css", "text/css"),
            "/app.js": ("app.js", "text/javascript"),
            "/map.js": ("map.js", "text/javascript"),
            "/geist.woff2": ("geist.woff2", "font/woff2"),
        }
        if url.path in assets:
            name, mime = assets[url.path]
            body = (Path("web") / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        query = dict(parse.parse_qsl(url.query))
        try:
            if url.path == "/api/board":
                slots, minutes = int(query.get("slots", 20)), int(
                    query.get("minutes", 60)
                )
                if not 0 <= slots <= 40 or not 0 <= minutes <= 120:
                    raise ValueError()
                board = sco(f"/dryshift/plan?slots={slots}&minutes={minutes}")
                board["onTime"] = sco(KPI + "values/DryOnTime")["values"][0]["value"]
                return self.send(200, board)
            if re.fullmatch("/api/lots/PART[0-9]{3}", url.path):
                day = date.fromisoformat(query.get("day", "2026-12-14"))
                if day > date(9999, 12, 10):
                    raise ValueError()
                sku = url.path.split("/")[-1]
                return self.send(200, sco(f"/dryshift/lots/{sku}?day={day}"))
            self.send(404, {"error": "Unknown route"})
        except ValueError:
            self.send(400, {"error": "Check the date or shift limits."})
        except OSError:
            self.send(502, {"error": "SCO unavailable. Try again shortly."})


if __name__ == "__main__":
    if sys.argv[1:] == ["bootstrap"]:
        try:
            bootstrap()
        except error.HTTPError as exc:
            print(exc.url, exc.code, exc.read().decode()[:900])
            raise
    else:
        ThreadingHTTPServer(("0.0.0.0", LISTEN_PORT), Handler).serve_forever()
