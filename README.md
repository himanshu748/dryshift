# DryShift

**TL;DR:** Humid air is on the way, the dry room has 20 free spaces and the crew has 60 minutes. Which lots should move first? Moving whatever expires first stages $38,385 of stock. **DryShift** finds three lots worth **$66,203** that fit the same limits. Both plans leave out stock that is already too close to expiry to ship.

The forecast also opens an issue in InterSystems Supply Chain Orchestrator (SCO), so the shift lead sees the alert and the move list together. DryShift was built for the [InterSystems Holiday Rush Supply Chain contest](https://openexchange.intersystems.com/contest/50), runs on SCO Community Edition 2026.1-1.7.3 and covers all four contest tasks.

**[Open the live app](https://dryshift.developer.iris-cloud.app/)** (no login) · [Watch the 3-minute demo](docs/dryshift-demo.mp4) · [Read the solver](iris/planner.py) · [Read the shift briefing](docs/shift-lead.pdf)

![DryShift shift board with three planned moves on the warehouse map](docs/board.png)

## Try it in two minutes

1. Open the [live app](https://dryshift.developer.iris-cloud.app/) with **Monday replay** selected at the top right. Select **+$27,818 vs. expiry-first** to see both plans side by side.
2. Close the panel and press **−** once under **Dry room spaces**. With 19 spaces, C-14 replaces C-15 and the plan becomes $64,223. Select **Reset** to go back.
3. Select **Peak humidity**. The hourly readings peak at 93%, which is above the 85% limit, so the SCO issue is open.
4. Open **Lot finder** and compare ship dates for peppermint bark (PART002). December 11 picks the lot expiring January 2. December 14 picks the one expiring January 9.

## What is interesting technically

- **The solver is exact.** A two-resource dynamic program runs inside IRIS as Embedded Python and finds the most valuable set of lots for the spaces and minutes available. The tests compare it with exhaustive search on small cases.
- **Report Studio is built inside DeepSeeWeb.** Drag IRIS BI widgets onto pages and export them as a PDF ([how it works](#report-studio-in-deepseeweb-dpi-i-282)). It implements community idea DPI-I-282 and is open upstream as [pull request #482](https://github.com/intersystems-community/DeepSeeWeb/pull/482).

The stock comes from the contest data and the forecast from the National Weather Service. Rack positions, indoor humidity and handling times are simulated. The [planning assumptions](#planning-assumptions) explain how.

## The four contest tasks

| Contest task | In DryShift |
| --- | --- |
| Supplier on-time KPI | A cube and the DryOnTime Business KPI: 1,006 of 1,267 due orders arrived in full on time (79.4%) |
| Next-expiring lot API | An IRIS REST route in SC that picks the earliest lot with more than 21 days left on ship day |
| Humidity alerts | A weather service in the SCO production drives the DryPeakRH Business KPI, which opens, updates or closes one SCO issue |
| Warehouse dashboard | The shift board above, plus a native IRIS BI dashboard with humidity and supplier deadlines |

## Live app and replay

The [GitHub Pages replay](https://himanshu748.github.io/dryshift/) runs the same interface on an exported SCO snapshot. The Developer Cloud demo connects to SCO and starts with the captured Monday forecast; use Fetch latest NWS to request current weather. The [exporter](export_demo.py) uses both planning policies for all 4,961 combinations of space and time. The [browser replay](web/replay.js) also handles date-based lot picks. Run the Docker edition for live NWS updates, native issues, IRIS REST calls and Power BI refresh.

## Run it

1. Install Git, Python 3.10+ and Docker with the Compose v2 or newer plugin. Start Docker with Linux containers. First install requires access to containers.intersystems.com, pm.community.intersystems.com and GitHub (codeload.github.com, or raw.githubusercontent.com as a fallback).
2. Run these commands in a terminal.

   ```sh
   git clone https://github.com/himanshu748/dryshift.git
   cd dryshift
   python3 -m install
   ```

3. Wait for both KPI values and the ready message. Open [the shift board](http://127.0.0.1:8094). The installer caches and verifies the official data and IPM installer. Fonts and Monday weather ship with the app. Fetching a new forecast requires access to api.weather.gov.

The installer starts an isolated SCO instance, loads the DryShift IPM module, imports the eight source tables, registers the REST application, adds the weather service to the running SCO production and registers both Business KPIs. The browser connects only to the local dashboard. The installer generates an administrative demo credential in the ignored local `.env` for the internal connection to this disposable instance.

To change ports, set `DRYSHIFT_PORT` (shift board) or `DRYSHIFT_IRIS_PORT` (DeepSeeWeb, default 52794) in your shell before installation and verification. To stop and resume, use `docker compose stop` and `docker compose start`. Running `python3 -m install` again refreshes the application using the existing snapshot. For a clean reset, `docker compose down` removes the local SCO instance and its data, then `python3 -m install` recreates it. Inspect startup failures with `docker compose logs sco desk`.

## Monday morning at CrunchCo

Sam has one hour of crew time. The forecast peaks at 93% outside the Harrisburg warehouse. Where should the crew start?

1. Open **Peak humidity**. The 12 hourly readings drive a native SCO issue at 85% or higher. **Fetch latest NWS** updates the shared forecast on demand. **Monday replay** restores the captured forecast for December 14, 2026, midnight through 11 a.m. Eastern.
2. Select the **C** rack label. Its simulated roll-up doors provide just one percentage point of shelter. The rack list shows which lots are on hold and which are exposed. The map shows stock by bin, with blue for planned moves and orange for remaining exposure.
3. Review the plan. A-08 and C-08 contain milk chocolate truffles. C-15 contains mixed holiday nuts. Together they use all 20 spaces. Select a move to locate its rack. Open **+$27,818 vs. expiry-first** for the two plans under identical limits. Reduce the available spaces or crew minutes and the optimizer chooses again.
4. Open **Review 3 moves** for the printable sheet with bin, lot ID, quantity, expiry and estimated handling time. Checks persist in this browser for the selected set. Sam confirms physical moves in the warehouse inventory system.
5. For packing, use **Lot finder**. Choose peppermint bark (PART002) and December 11 to pick 1,560 units expiring January 2. Change the date to December 14. The first lot now has only 19 days left, so the API picks the 880 units expiring January 9.
6. Open **Suppliers** to plan calls. Prairie Crunch Snacks missed 88 of 199 deadlines. Golden Oven Bakery missed 93 of 221. Across all suppliers, 1,006 of 1,267 due purchase orders arrived in full on time.
7. In **Briefing**, choose **Floor crew**, move Outdoor humidity to the top, then choose **Print or save PDF**. Switch to **Purchasing** to put supplier calls first. Each team has its own saved widget list in this browser.

### Report Studio in DeepSeeWeb (DPI-I-282)

The [Community Opportunity DPI-I-282](https://ideas.intersystems.com/ideas/DPI-I-282) asks for IRIS BI widgets arranged on one or several lists and printed to PDF, inside DeepSeeWeb. DryShift ships that feature as a change to DeepSeeWeb itself: [report-studio.patch](deepseeweb/report-studio.patch) applies to [intersystems-community/DeepSeeWeb](https://github.com/intersystems-community/DeepSeeWeb) 4.0.33 and adds **Report Studio**. It is also open upstream as [pull request #482](https://github.com/intersystems-community/DeepSeeWeb/pull/482). The installer installs DeepSeeWeb from the IPM registry and deploys the [built app](deepseeweb/dsw-report-studio.zip) to `/dsw/` on the local SCO web server.

![Report Studio in DeepSeeWeb with the DryShift Monday dashboard laid out on A4 pages](docs/report-studio.png)

1. Open [DeepSeeWeb](http://127.0.0.1:52794/dsw/index.html#/SC/DryShift/Monday.dashboard). Sign in as `DryDesk` with the `DRY_KEY` value from `.env` and namespace `SC`.
2. Select **Report Studio** in the header. The first visit lays out both Monday widgets, Outdoor humidity and Supplier deadlines, on an A4 page behind a cover page.
3. Drag widgets from the library onto pages, or press **+**. The dashboard picker adds widgets from any other dashboard in SC, so one report can combine several dashboards. Each page has a heading, one or two columns and blocks in four heights. Note blocks hold commentary for the floor crew.
4. Select **Export PDF**. DeepSeeWeb writes `<title>-<date>.pdf` with a cover and contents, page numbers, bookmarks and a searchable text layer, like [this Monday report](docs/report-studio-sample.pdf). **Print** sends the same pages to the browser print dialog.

Every block is drawn through DeepSeeWeb's own single-widget mode at the exact size it has on the page, so the PDF matches the editor. Reports are saved per namespace in the browser and move between browsers with **Export layout** and **Import layout**. The studio has light and [dark](docs/report-studio-dark.png) modes and keyboard shortcuts. To use a different port, set `DRYSHIFT_IRIS_PORT` before installation.

DryShift's own shift board keeps its role-based [briefing](docs/shift-lead.pdf) (step 7 above), which pairs the same MDX queries with the move plan through [Dry.Api](iris/Dry/Api.cls). [Dry.Briefing](iris/Dry/Briefing.cls) creates the native `DryShift/Monday.dashboard` and its two pivots that both reports read.

### Power BI · Where is stock still exposed?

Open [DryShift.pbip](powerbi/DryShift.pbip) from the cloned repo in current Power BI Desktop for Windows with Power BI projects and PBIR enabled. Start the local Docker edition on port 8094 first. Choose **Refresh** and **Anonymous** for the local source. The [Power Query model](powerbi/DryShift.SemanticModel/model.bim) imports the current IRIS plan for 20 spaces and 60 minutes. These parameters are independent of the browser controls.

1. On Monday replay select **Move**. Expect three bins, 7,728 units, 54 minutes and $66,203 in purchase value.
2. Select **Still exposed**. Rack B has the most remaining purchase value at $56,560.25. Select B to see the products, bins, expiries and handling times to check if space opens up.

Power BI Desktop 2.160.1233.0 on Windows Server 2022 refreshed the report twice using a local replay of the response captured from SCO on Linux. Selecting rack B under **Still exposed** narrowed the table to six bins, 12,609 units and 82 crew minutes. Clearing the selection restored all racks.

## What SCO runs

| Warehouse question | Implementation |
| --- | --- |
| Who delivers on time? | [Receipt facts](iris/load.py) join PO and shipment lines. Only delivered quantities received by the requested calendar date count. Every line must be complete. Each order due through Dec 11 counts once. [DryDeliveries](iris/Dry/Deliveries.cls) exposes the supplier dimension and the DryOnTime Business KPI. |
| What can ship? | [Dry.Api](iris/Dry/Api.cls) serves IRIS REST in SC. [Embedded Python](iris/planner.py) reads SC_Data.ProductInventory at LOC-WARE-001, orders by expiration timestamp and UID, and requires positive quantity and expiry strictly after ship date plus 21 calendar days. A missing eligible lot returns JSON null. |
| Should we open an issue? | [DryShift Weather](iris/Dry/Weather.cls) is an Ens.BusinessService in SC.Core.BP.SCDefaultProduction. It persists the NWS hours, rebuilds [DryForecast](iris/Dry/Forecast.cls), evaluates the DryPeakRH Business KPI and opens, updates or closes one SC_Data.Issue per warehouse. A failed NWS fetch leaves the previous feed in place. |
| Which lots should move? | The [dashboard](web/app.js) combines the SCO KPI, supplier MDX slices, expiry holds and the [rack map](web/map.js). The [planner](iris/planner.py) runs inside IRIS. Docker's second container serves the interface and forwards a small set of routes to IRIS. |

### Planning assumptions

All inventory stays anchored to the Dec 11 snapshot and the board uses Dec 14 as ship day. Switching weather changes only the forecast. The planning model assigns each lot a bin, subtracts the rack's shelter allowance from peak outdoor humidity and flags eligible stock at or above the product threshold. The indoor estimates, handling limits and travel times are simulated planning inputs. Check actual conditions on site.

The solver considers each exposed lot once. It rounds space up to whole pallet positions and charges two minutes per position plus the rack's travel time. A two-dimensional dynamic program keeps the highest purchase value in cents for each feasible pair of spaces and minutes. Equal values favor less time, then fewer spaces. The comparison walks exposed lots in expiry order and takes each lot that still fits. Shipping picks always use FEFO.

Dollar amounts use the quantity-weighted purchase cost of each item from the snapshot. The difference measures stock value relocated. Actual spoilage and savings depend on warehouse conditions.

## IPM deployment

**From the public IPM registry.** `dryshift` 1.1.1 is published on the InterSystems package registry ([pm.community.intersystems.com/packages/dryshift](https://pm.community.intersystems.com/packages/dryshift), linked from [Open Exchange](https://openexchange.intersystems.com/package/DryShift)). On any SCO instance with IPM and internet access, in the SC namespace:

```
SC> zpm "install dryshift"
SC> zpm "list"
```

Installation succeeded when the output shows `Activate SUCCESS` and `zpm "list"` lists `dryshift 1.1.1`. The registry archive was checked on Dec 19, 2026: installed with `zpm "install dryshift 1.1.1"` on an SCO CE `2026.1-1.7.3` container with IPM 0.10.11, it reached `Activate SUCCESS` and `zpm "list"` showed `dryshift 1.1.1`.

The installer adds IPM 0.10.11 and loads [the package](https://github.com/himanshu748/dryshift/blob/main/module.xml) in SC. The package installs the Dry classes and copies both Python modules into IRIS. The Compose mounts supply planning data. Use the full installer above for the initial load, production setup, REST registration and KPI definitions. To reload only the package and check the dashboard on an installed instance, run this from the checkout in a POSIX shell.

Run `python3 -m install` first when upgrading a pre-IPM installation. It reuses the SCO container with its existing health check and preserves saved dashboard layouts and pivot filters. These reload commands send the current manifest to that container using the original source mount.

```sh
docker compose exec -T sco sh -ec '
  mkdir -p /tmp/dryshift-ipm
  ln -sfn /dryshift/iris /tmp/dryshift-ipm/iris
  cat > /tmp/dryshift-ipm/module.xml
' < module.xml &&
docker compose exec -T sco iris session IRIS -U SC <<'IRIS'
zpm "load /tmp/dryshift-ipm"
zpm "list"
write ##class(%DeepSee.UserLibrary.Utils).%FolderItemExists("DryShift/Monday.dashboard"),!
halt
IRIS
```

Look for `Activate SUCCESS`, `dryshift 1.1.1` and a final `1` for the dashboard.

For a standalone installation of the SCO components, download [DryShift 1.1.1](https://himanshu748.github.io/dryshift/dryshift-1.1.1.tgz) and verify its [SHA-256](https://himanshu748.github.io/dryshift/dryshift-1.1.1.tgz.sha256). Copy the archive into `/tmp` on a fresh SCO CE instance with IPM enabled. In the SC terminal run `zpm "load /tmp/dryshift-1.1.1.tgz"` followed by `zpm "list"`. Expect `Activate SUCCESS` and `dryshift 1.1.1`. This installs the eight classes and both Python modules. The full installer supplies the demo data, dashboard and configuration.

To rebuild the archive from the source installation, run `zpm "package dryshift -path /tmp/dryshift-package"` in SC. IPM appends `.tgz`.

## Verify the installation

With Monday replay selected, run the checks from the repository root.

```sh
python3 -m unittest discover -s tests -v
curl 'http://127.0.0.1:8094/api/lots/PART002?day=2026-12-14'
curl 'http://127.0.0.1:8094/api/board?slots=20&minutes=60'
```

The tests compare the optimizer with exhaustive search on small cases, exercise the API at the cutoff and check the replay, cube totals and move values. Two more check that DeepSeeWeb on the SCO web server serves Report Studio and reads both Monday widgets. The board accepts 0–40 spaces and 0–120 minutes. To inspect the issue directly, run the following in a POSIX shell.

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
| Embedded Python | [IRIS entry point](iris/Dry/Api.cls) and [two-resource solver](iris/planner.py). Change crew minutes to recalculate. | + |
| Docker Container Usage | [Compose](compose.yaml) and [installer](install.py) launch the specified SCO release. | + |
| Business Intelligence Visualization | [Power BI project](powerbi/DryShift.pbip) · Filter remaining exposure by rack and inspect bins. [Windows Desktop refresh and filter results](#power-bi--where-is-stock-still-exposed) using a captured SCO response. | + |
| IPM Package Deployment | Published on the public IPM registry as [`dryshift` 1.1.1](https://pm.community.intersystems.com/packages/dryshift): `zpm "install dryshift"` then `zpm "list"` ([install and verify](#ipm-deployment)). Registry archive checked on a fresh SCO CE instance (`Activate SUCCESS`). Offline copy: [dryshift-1.1.1.tgz](https://himanshu748.github.io/dryshift/dryshift-1.1.1.tgz). | + |
| Online Demo | [Live app on InterSystems Developer Cloud](https://dryshift.developer.iris-cloud.app/) · The full SCO CE container, deployed from this repository's `Dockerfile` (see [devcloud/](devcloud/)), with live NWS updates. Also an [interactive Monday replay](https://himanshu748.github.io/dryshift/) on a public snapshot. No login required for either. | + |
| Implement an InterSystems Community Idea | [DPI-I-282](https://ideas.intersystems.com/ideas/DPI-I-282) · Built inside DeepSeeWeb: [Report Studio](#report-studio-in-deepseeweb-dpi-i-282) arranges widgets from one or several IRIS BI dashboards on pages and exports them as a PDF. [Pull request #482 to DeepSeeWeb](https://github.com/intersystems-community/DeepSeeWeb/pull/482) · [source patch](deepseeweb/report-studio.patch), deployed by the installer at `/dsw/` · [Sample PDF](docs/report-studio-sample.pdf). | + |
| Find a Bug in Supply Chain Orchestrator | First bug: [#72](https://github.com/intersystems-community/sco-bug-reports/issues/72) OpenAPI marks only `uid` required, the API demands `siteLocationId`/`lineNumber`. Second bug: [#73](https://github.com/intersystems-community/sco-bug-reports/issues/73) OpenAPI gives the wrong type for `hasContract` and `weight`. Both reproduced on a fresh SCO CE `2026.1-1.7.3` container. | + |
| Complete the Survey | Submitted the SCO contest participant questionnaire on Dec 14, 2026 with this app's Open Exchange link. | + |
| First Article on Developer Community | Published Dec 14, 2026: https://community.intersystems.com/post/weather-forecast-sco-issue-humidity-alerts-intersystems-supply-chain-orchestrator | + |
| Second Article on Developer Community | Published Dec 14, 2026: https://community.intersystems.com/post/20-spaces-60-minutes-two-resource-planner-embedded-python-and-printable-iris-bi-briefings | + |
| Video | [Sam's Monday with DryShift](docs/dryshift-demo.mp4) · 2 min 59 sec, captioned: the humidity alert, the move plan, supplier deadlines, then Report Studio in DeepSeeWeb building and exporting the PDF briefing ([source](video/)). Also the shorter [Monday walkthrough](https://himanshu748.github.io/dryshift/dryshift.mp4), 1 min 20 sec. | + |

## Sources and licenses

- [CrunchCo snapshot](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) · The installer checks [SHA-256 digests](data/source.sha256) for eight CSVs and InterSystems Corporation's MIT license before loading.
- [NWS Harrisburg forecast](https://api.weather.gov/gridpoints/CTP/109,38/forecast/hourly) · Grid CTP 109,38 for the [warehouse coordinates](https://api.weather.gov/points/40.2641,-76.7954). The [replay](data/monday.json) retains the issue time and 12 hourly humidity values from the Dec 13 forecast.
- [Geist](web/OFL.txt) · SIL Open Font License. DryShift source uses the [MIT License](LICENSE).
