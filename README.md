# DryShift

**TL;DR** · DryShift helps CrunchCo decide which lots to move before a humid shift. Give it 20 dry room spaces and 60 crew minutes. On the Monday replay, it selects three lots worth **$66,203** in 54 minutes. Moving the earliest expiries that fit would stage $38,385. Both plans exclude stock inside the 21-day shipping hold.

Built for the [InterSystems Holiday Rush Supply Chain contest](https://openexchange.intersystems.com/contest/50). The app runs on InterSystems Supply Chain Orchestrator Community Edition 2026.1-1.7.3.

## Run it

1. Install Git, Python 3.10+ and Docker with the Compose v2 or newer plugin. Start Docker with Linux containers. The initial pull requires access to containers.intersystems.com.
2. Run these commands in a terminal.

   ```sh
   git clone https://github.com/himanshu748/dryshift.git
   cd dryshift
   python3 install.py
   ```

3. Wait for both KPI values and the ready message. Open [the shift board](http://127.0.0.1:8094). All data, fonts and Monday weather are included. Fetching a new forecast requires access to api.weather.gov.

The installer starts an isolated SCO instance, imports the eight source tables, compiles the IRIS classes, registers the REST application, adds the weather service to the running SCO production and registers both Business KPIs. The browser connects only to the local dashboard. The installer generates an administrative demo credential in the ignored local `.env` for the internal connection to this disposable instance.

To change ports, set `DRYSHIFT_PORT` in your shell before installation and verification. To stop and resume, use `docker compose stop` and `docker compose start`. Running `python3 install.py` again refreshes the application using the existing snapshot. For a clean reset, `docker compose down` removes the local SCO instance and its data, then `python3 install.py` recreates it. Inspect startup failures with `docker compose logs sco desk`.

## Monday morning at CrunchCo

Sam has one hour of crew time. The forecast peaks at 93% outside the Harrisburg warehouse. Where should the crew start?

1. Open **Peak humidity**. The 12 hourly readings drive a native SCO issue at 85% or higher. **Fetch latest NWS** updates the shared forecast on demand. **Monday replay** restores the captured forecast for December 14, 2026, midnight through 11 a.m. Eastern.
2. Select the **C** rack label. Its simulated roll-up doors provide just one percentage point of shelter. The rack list shows which lots are on hold and which are exposed. The map shows stock by bin, with blue for planned moves and orange for remaining exposure.
3. Review the plan. A-08 and C-08 contain milk chocolate truffles. C-15 contains mixed holiday nuts. Together they use all 20 spaces. Select a move to locate its rack. Open **+$27,818 vs. expiry-first** for the two plans under identical limits. Reduce the available spaces or crew minutes and the optimizer chooses again.
4. Open **Review 3 moves** for the printable sheet with bin, lot ID, quantity, expiry and estimated handling time. Checks persist in this browser for the selected set. Sam confirms physical moves in the warehouse inventory system.
5. For packing, use **Lot finder**. Choose peppermint bark (PART002) and December 11 to pick 1,560 units expiring January 2. Change the date to December 14. The first lot now has only 19 days left, so the API picks the 880 units expiring January 9.
6. Open **Suppliers** to plan calls. Prairie Crunch Snacks missed 88 of 199 deadlines. Golden Oven Bakery missed 93 of 221. Across all suppliers, 1,006 of 1,267 due purchase orders arrived in full on time.

## What SCO runs

| Warehouse question | Implementation |
| --- | --- |
| Who delivers on time? | [Receipt facts](iris/load.py) join PO and shipment lines. Only delivered quantities received by the requested calendar date count. Every line must be complete. Each order due through Dec 11 counts once. [DryDeliveries](iris/Deliveries.cls) exposes the supplier dimension and the DryOnTime Business KPI. |
| What can ship? | [Dry.Api](iris/Api.cls) serves IRIS REST in SC. [Embedded Python](iris/planner.py) reads SC_Data.ProductInventory at LOC-WARE-001, orders by expiration timestamp and UID, and requires positive quantity and expiry strictly after ship date plus 21 calendar days. A missing eligible lot returns JSON null. |
| Should we open an issue? | [DryShift Weather](iris/Weather.cls) is an Ens.BusinessService in SC.Core.BP.SCDefaultProduction. It persists the NWS hours, rebuilds [DryForecast](iris/Forecast.cls), evaluates the DryPeakRH Business KPI and opens, updates or closes one SC_Data.Issue per warehouse. A failed NWS fetch leaves the previous feed in place. |
| Which lots should move? | The [dashboard](web/app.js) combines the SCO KPI, supplier MDX slices, expiry holds and the [rack map](web/map.js). The [planner](iris/planner.py) runs inside IRIS. Docker's second container serves the interface and forwards a small set of routes to IRIS. |

### Planning assumptions

All inventory stays anchored to the Dec 11 snapshot and the board uses Dec 14 as ship day. Switching weather changes only the forecast. The planning model assigns each lot a bin, subtracts the rack's shelter allowance from peak outdoor humidity and flags eligible stock at or above the product threshold. The indoor estimates, handling limits and travel times are simulated planning inputs. Check actual conditions on site.

The solver considers each exposed lot once. It rounds space up to whole pallet positions and charges two minutes per position plus the rack's travel time. A two-dimensional dynamic program keeps the highest purchase value in cents for each feasible pair of spaces and minutes. Equal values favor less time, then fewer spaces. The comparison walks exposed lots in expiry order and takes each lot that still fits. Shipping picks always use FEFO.

Dollar amounts use the quantity-weighted purchase cost of each item from the snapshot. The difference measures stock value relocated. Actual spoilage and savings depend on warehouse conditions.

## Verify the installation

With Monday replay selected, run the checks from the repository root.

```sh
python3 -m unittest discover -s tests -v
curl 'http://127.0.0.1:8094/api/lots/PART002?day=2026-12-14'
curl 'http://127.0.0.1:8094/api/board?slots=20&minutes=60'
```

The tests compare the optimizer with exhaustive search on small cases, exercise the API at the cutoff and check the replay, cube totals and move values. The board accepts 0–40 spaces and 0–120 minutes. To inspect the issue directly, run the following in a POSIX shell.

```sh
docker compose exec -T sco iris session IRIS -U SC <<'IRIS'
do $SYSTEM.SQL.Shell()
SELECT uid, status, triggerObjectId, description FROM SC_Data.Issue WHERE triggerObjectId='DryPeakRH'
quit
halt
IRIS
```

Expect one open row for DryShift-LOC-WARE-001 on the replay.

## Bonus Table

| Bonus Title | Proof | Added |
| --- | --- | --- |
| Build Your Own Dataset | [120 lot placements](data/bins.csv), [six rack profiles](data/racks.csv) and [16 handling rules](data/handling.csv) drive the eligibility and move calculation. | + |
| Embedded Python | [IRIS entry point](iris/Api.cls) and [two-resource solver](iris/planner.py). Change crew minutes to recalculate. | + |
| Docker Container Usage | [Compose](compose.yaml) and [installer](install.py) launch the specified SCO release. | + |
| Business Intelligence Visualization | | |
| IPM Package Deployment | | |
| Online Demo | | |
| Implement an InterSystems Community Idea | | |
| Find a Bug in Supply Chain Orchestrator | | |
| Complete the Survey | | |
| First Article on Developer Community | | |
| Second Article on Developer Community | | |
| Video | | |

## Sources and licenses

- [CrunchCo snapshot](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) · The bundled [archive](data/crunchco.zip) contains the eight CSVs used here and InterSystems Corporation's MIT license.
- [NWS Harrisburg forecast](https://api.weather.gov/gridpoints/CTP/109,38/forecast/hourly) · Grid CTP 109,38 for the [warehouse coordinates](https://api.weather.gov/points/40.2641,-76.7954). The [replay](data/monday.json) retains the issue time and 12 hourly humidity values from the Dec 13 forecast.
- [Geist](web/OFL.txt) · SIL Open Font License. DryShift source uses the [MIT License](LICENSE).
