import { drawMap } from "./map.js";

const replayOnly = document.body.hasAttribute("data-demo");

const $ = (selector) => document.querySelector(selector);
const page = $("#page");
const dialog = $("dialog");
const notice = $("#notice");
const money = (cents) =>
  (cents / 100).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: cents % 100 ? 2 : 0,
  });
const sum = (rows, field) => rows.reduce((total, row) => total + row[field], 0);
const fmt = (n) => n.toLocaleString("en-US");
const short = (name) => name.split(" (")[0];
const date = (iso) =>
  new Date(iso.slice(0, 10) + "T12:00:00").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
const icon = (name) => '<i data-icon="' + name + '"></i>';
const paths = {
  pin: "M12 22 Q4 14 4 9 A8 8 0 1 1 20 9 Q20 14 12 22 M15 9 A3 3 0 1 1 9 9 A3 3 0 1 1 15 9",
  info: "M22 12A10 10 0 1 1 2 12 A10 10 0 1 1 22 12 M12 11V16 M12 7.5v.2",
  water: "M12 2 Q5 10 5 14 A7 7 0 0 0 19 14 Q19 10 12 2 M9 14 Q9 16 11 17",
  cube: "M12 2L22 7.5V17L12 22L2 17V7.5Z M2 7.5L12 13L22 7.5 M12 13V22 M7 5L17 10",
  truck:
    "M2 17V5H14V17H9 M14 9H19L22 13V17H20 M14 17H16 M9 17A2.5 2.5 0 1 1 4 17A2.5 2.5 0 1 1 9 17 M20 17A2 2 0 1 1 16 17 A2 2 0 1 1 20 17",
  clock: "M22 12A10 10 0 1 1 2 12 A10 10 0 1 1 22 12 M12 6V12L16 14",
  arrow: "M4 12H20 M14 6L20 12L14 18",
  more: "M9 5L16 12L9 19",
  close: "M5 5L19 19 M19 5L5 19",
  list: "M4 6H5 M4 12H5 M4 18H5 M9 6H21 M9 12H21 M9 18H21",
  layers: "M12 3L22 8L12 13L2 8Z M2 12L12 17L22 12 M2 16L12 21L22 16",
  print: "M6 8V3H18V8 M6 17H2V8H22V17H18 M6 14H18V22H6Z M18 11H19",
  weather:
    "M7 16H5A4 4 0 0 1 5 8 A7 7 0 0 1 18 8 A4 4 0 0 1 19 16H17 M10 14L8 20 M15 14L13 20",
};
function paintIcons() {
  document.querySelectorAll("[data-icon]:empty").forEach((i) => {
    const c = document.createElement("canvas");
    c.width = c.height = 72;
    c.setAttribute("aria-hidden", "true");
    i.append(c);
    const ctx = c.getContext("2d");
    ctx.scale(3, 3);
    ctx.lineCap = ctx.lineJoin = "round";
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = getComputedStyle(i).color;
    ctx.stroke(new Path2D(paths[i.dataset.icon]));
  });
}
let board,
  focus,
  selected,
  exposed,
  hold,
  supply,
  latest = 0;
let view = "map";
const showError = (msg) => {
  notice.hidden = false;
  notice.textContent = msg;
};
async function get(path, options) {
  if (replayOnly) {
    const { replay } = await import("./replay.js");
    return replay(path);
  }
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error);
  return data;
}
async function refresh(slots = 20, minutes = 60) {
  const token = ++latest;
  notice.hidden = true;
  page.setAttribute("aria-busy", "true");
  try {
    const next = await get("/api/board?slots=" + slots + "&minutes=" + minutes);
    if (token !== latest) return;
    board = next;
    board.suppliers.sort((a, b) => a.rate - b.rate);
    focus = null;
    selected = board.lots
      .filter((l) => board.selected.includes(l.id))
      .sort((a, b) => b.cents - a.cents);
    exposed = board.lots.filter((l) => l.exposed);
    hold = board.lots.filter((l) => !l.eligible);
    supply = new Map(board.lots.map((l) => [l.sku, l.name]));
    render();
  } catch (e) {
    showError(e.message);
    if (!board)
      page.innerHTML = '<button onclick="location.reload()">Retry</button>';
  } finally {
    if (token === latest) page.removeAttribute("aria-busy");
  }
}
function open(title, body) {
  $("#details").innerHTML =
    '<div class="row modal-head"><h2>' +
    title +
    '</h2><button aria-label="Close" class="square" id="close">' +
    icon("close") +
    "</button></div>" +
    body;
  if (!dialog.open) dialog.showModal();
  $("#close").onclick = () => dialog.close();
  dialog.scrollTop = 0;
  paintIcons();
}
function humidityChart(w) {
  return `<div class="chart">${w.hours.map(([time, rh]) => `<div><small>${rh}%</small><i style="height:${rh}px" class="${rh >= w.threshold ? "high" : ""}"></i><small>${time.slice(11, 13)}h</small></div>`).join("")}</div>`;
}
function forecast() {
  const w = board.weather;
  open(
    "Humidity forecast",
    `
    <p>Harrisburg, PA · ${date(w.hours[0][0])} · Eastern time</p>
    ${humidityChart(w)}
    <h3>${w.issue ? "Open SCO issue · " + w.issue : "No open humidity issue"}</h3>
    <p>DryPeakRH opens an issue at ${w.threshold}% outdoor humidity. Rack values model shelter inside the warehouse. Check conditions on site before moving stock.</p>
    <p><a href="${w.source}" target="_blank" rel="noopener">NWS hourly forecast</a> · ${w.mode === "live" ? "Fetched on request" : "Monday replay"} · Issued ${new Date(w.updated).toLocaleString("en-US", { timeZone: "America/New_York" })} ET</p>
    <p>Changing the forecast updates the shared SCO issue and recalculates the plan against the same inventory snapshot.</p>
    <div class="actions"><button id="replay">Monday replay</button><button id="live" class="primary">Fetch latest NWS</button></div>
    <p id="feed-error" role="alert"></p>`,
  );
  if (replayOnly) {
    const controls = dialog.querySelector(".actions");
    controls.previousElementSibling.textContent =
      "This demo uses the Monday forecast. Run the Docker edition to refresh NWS and update the SCO issue.";
    controls.remove();
    return;
  }
  for (const mode of ["live", "replay"]) {
    $("#" + mode).onclick = async () => {
      dialog
        .querySelectorAll(".actions button")
        .forEach((b) => (b.disabled = true));
      $("#feed-error").textContent = "Updating SCO…";
      try {
        await get("/api/weather/" + mode, {
          method: "POST",
          headers: { "X-DryShift": "1" },
        });
        dialog.close();
        await refresh(board.slots, board.minutes);
      } catch (e) {
        $("#feed-error").textContent = e.message;
        dialog
          .querySelectorAll(".actions button")
          .forEach((b) => (b.disabled = false));
      }
    };
  }
}
function lotRows(rows) {
  return (
    rows
      .map(
        (
          l,
        ) => `<div class="lot-row"><code>${l.bin}</code><div><strong>${l.name}</strong><small>${l.sku} · ${fmt(l.qty)} units · Exp. ${date(l.expiry)}</small></div>
      <span class="tag ${l.exposed ? "warn" : ""}">${board.selected.includes(l.id) ? "Move" : l.exposed ? "Exposed" : l.eligible ? "Clear" : "Hold"}</span></div>`,
      )
      .join("") || "<p>No matching stock.</p>"
  );
}
function rack(code) {
  const r = board.racks[code];
  open(
    "Rack " + code + " · " + r.label,
    `<p>${Math.max(0, board.weather.peak - r.buffer)}% modeled peak humidity · ${r.travelMinutes} min base travel</p>` +
      lotRows(
        board.lots
          .filter((l) => l.bin[0] === code)
          .sort((a, b) => a.bin.localeCompare(b.bin)),
      ),
  );
}
function ticket() {
  const key = "dryshift/" + board.day + "/" + board.selected.join(",");
  const done = new Set(JSON.parse(localStorage.getItem(key) || "[]"));
  open(
    "Dry room move sheet",
    `
    <p>CrunchCo · ${date(board.day)} · ${sum(selected, "slots")} spaces · ${sum(selected, "minutes")} crew min</p>
    ${selected.map((l) => `<label class="task"><input type="checkbox" value="${l.id}" ${done.has(l.id) ? "checked" : ""}><span><b>${l.bin} → Dry room · ${short(l.name)}</b><small>${l.sku} · ${fmt(l.qty)} units · ${l.slots} spaces · ${l.minutes} min</small><small>Lot ${l.id}</small><small>Expires ${date(l.expiry)} · ${l.rh}% modeled RH vs ${l.limit}% limit</small></span></label>`).join("")}
    <p id="progress"></p><p>Checks are saved on this device for this plan. Confirm each physical move in your inventory system.</p>
    <button class="primary" id="print">${icon("print")} Print move sheet</button>`,
  );
  const progress = () =>
    ($("#progress").textContent =
      done.size + " of " + selected.length + " moves checked");
  progress();
  dialog.querySelectorAll("input").forEach(
    (box) =>
      (box.onchange = () => {
        if (box.checked) done.add(box.value);
        else done.delete(box.value);
        localStorage.setItem(key, JSON.stringify([...done]));
        progress();
      }),
  );
  $("#print").onclick = () => window.print();
}
function stepper(field, title, step, max) {
  const value = board[field];
  return `<label>${title}<span class="stepper">
    <button data-adjust="${field}" data-step="-${step}" aria-label="Decrease ${title}" ${value <= 0 ? "disabled" : ""}>−</button>
    <output>${value}</output>
    <button data-adjust="${field}" data-step="${step}" aria-label="Increase ${title}" ${value >= max ? "disabled" : ""}>+</button>
  </span></label>`;
}
function metric(id, symbol, label, value, caption) {
  return `<button class="metric" id="${id}"><span class="metric-title">${icon(symbol)}${label}${icon("more")}</span>
  <b>${value}</b><small>${caption}</small></button>`;
}
function dashboard() {
  const w = board.weather;
  const total = sum(board.lots, "qty");
  const value = sum(selected, "cents");
  const baseline = exposed.filter((l) => board.baseline.includes(l.id));
  const difference = value - sum(baseline, "cents");
  const capacity = sum(selected, "slots");
  const minutes = sum(selected, "minutes");
  page.innerHTML = `
    <div class="row heading">
      <div><h1>Shift board</h1><p>CrunchCo Distribution <span>·</span> Monday, Dec 14, 2026</p></div>
      <button class="weather" id="weather">${icon("weather")}${w.mode === "replay" ? "Monday replay" : "NWS forecast"}${icon("more")}</button>
    </div>
    <section class="stats">
      ${metric("humidity", "water", "Peak humidity", w.peak + "%", '<span class="' + (w.issue ? "hot" : "") + '">' + (w.issue ? "High · SCO issue open" : "Below alert level") + "</span>")}
      ${metric("exposed", "cube", "Exposed stock", fmt(sum(exposed, "qty")), "Across " + exposed.length + " sellable lots")}
      ${metric("held", "clock", "Shipping hold", ((sum(hold, "qty") / total) * 100).toFixed(1) + "%", fmt(sum(hold, "qty")) + " units · ≤ 21 days left")}
      ${metric("delivery", "truck", "Supplier on-time", board.onTime.toFixed(1) + "%", fmt(sum(board.suppliers, "due")) + " orders due by Dec 11")}
    </section>
    <div class="workspace">
      <section class="card floor">
        <div class="row floor-head"><h2>Warehouse floor</h2>
          <div class="toggle"><button id="map" aria-pressed="${view === "map"}">${icon("layers")}Map</button><button id="list" aria-pressed="${view === "list"}">${icon("list")}List</button></div>
        </div>
        <div id="visual"></div>
        <div class="legend"><span>Planned move</span><span>Exposed</span><span>Clear</span><span>On hold</span></div>
      </section>
      <section class="card plan">
        <div class="row"><h2>Move plan</h2><button class="plain" id="reset">Reset</button></div>
        <div class="controls">${stepper("slots", "Dry room spaces", 1, 40)}${stepper("minutes", "Crew minutes", 5, 120)}</div>
        <div class="result"><small>Stock value to move</small><strong>${money(value)}</strong>
        <span>${capacity} of ${board.slots} spaces · ${minutes} of ${board.minutes} min</span>
        <button id="compare">+${money(difference)} vs. expiry-first ${icon("more")}</button></div>
        <div class="moves">${selected.map((l) => `<button data-bin="${l.bin}"><code>${l.bin}</code><span>${short(l.name)}<small>${fmt(l.qty)} units · ${l.minutes} min</small></span>${icon("more")}</button>`).join("") || "<p>" + (exposed.length ? "Increase space or time to fit a whole lot." : "No eligible lots reach their humidity limit.") + "</p>"}</div>
        <button class="primary" id="ticket" ${selected.length ? "" : "disabled"}>Review ${selected.length} move${selected.length === 1 ? "" : "s"} ${icon("arrow")}</button>
      </section>
    </div>
    <footer>Inventory snapshot · Dec 11, 2026 <span>Simulated racks and indoor humidity</span><button class="plain" id="logic">How moves are chosen</button></footer>`;
  function visualize() {
    const container = $("#visual");
    if (view === "list") {
      container.innerHTML =
        '<div class="stock">' +
        lotRows([...board.lots].sort((a, b) => a.bin.localeCompare(b.bin))) +
        "</div>";
    } else {
      container.innerHTML =
        '<div class="scene"><canvas width="1600" height="824" aria-label="Isometric warehouse with six racks. Select a rack for lot details."></canvas></div>';
      drawMap($(".scene"), board, focus, rack);
    }
    $("#list").setAttribute("aria-pressed", view === "list");
    $("#map").setAttribute("aria-pressed", view === "map");
  }
  visualize();
  for (const mode of ["map", "list"])
    $("#" + mode).onclick = () => {
      view = mode;
      visualize();
    };
  $("#humidity").onclick = $("#weather").onclick = forecast;
  $("#delivery").onclick = () => (location.hash = "suppliers");
  $("#exposed").onclick = () =>
    open(
      "Exposed stock",
      "<p>" +
        money(sum(exposed, "cents")) +
        " in sellable lots at or above their modeled humidity limit.</p>" +
        lotRows(exposed),
    );
  $("#held").onclick = () =>
    open(
      "Shipping hold",
      "<p>Expired or within 21 days of expiry on Dec 14. These lots are excluded from the plan.</p>" +
        lotRows(hold),
    );
  $("#reset").onclick = () => refresh();
  $("#ticket").onclick = ticket;
  $("#compare").onclick = () =>
    open(
      "Compare move plans",
      `
    <p>Each plan can use up to ${board.slots} spaces and ${board.minutes} crew minutes. Expiry-first takes exposed lots in expiry order, skipping any that no longer fit.</p>
    <h3>DryShift · ${money(value)}</h3>
    <p>${capacity} spaces · ${minutes} min · ${fmt(sum(selected, "qty"))} units</p>
    ${lotRows(selected)}
    <h3>Expiry-first · ${money(sum(baseline, "cents"))}</h3>
    <p>${sum(baseline, "slots")} spaces · ${sum(baseline, "minutes")} min · ${fmt(sum(baseline, "qty"))} units</p>
    ${lotRows(baseline)}
    <p>Difference in purchase value moved · ${money(difference)}. Shipping picks still follow first-expiring, first-out.</p>`,
    );
  $("#logic").onclick = about;
  document.querySelectorAll("[data-adjust]").forEach(
    (button) =>
      (button.onclick = () => {
        const limits = { slots: board.slots, minutes: board.minutes };
        limits[button.dataset.adjust] += Number(button.dataset.step);
        refresh(limits.slots, limits.minutes);
      }),
  );
  document.querySelectorAll("[data-bin]").forEach(
    (button) =>
      (button.onclick = () => {
        focus = button.dataset.bin === focus ? null : button.dataset.bin;
        document
          .querySelectorAll("[data-bin]")
          .forEach((b) =>
            b.classList.toggle("chosen", b.dataset.bin === focus),
          );
        view = "map";
        visualize();
        if (innerWidth < 850) $("#visual").scrollIntoView({ block: "center" });
      }),
  );
}
function about() {
  open(
    "How moves are chosen",
    `<p>CrunchCo’s Dec 11 SCO snapshot supplies the lots, costs and supplier history. The shift uses Monday, Dec 14 as the shipping date.</p>
    <h3>Screen each lot</h3><p>Keep positive stock with more than 21 days left. Subtract each rack’s shelter allowance from the NWS outdoor peak and flag lots at or above their product limit.</p>
    <h3>Fit whole lots</h3><p>Embedded Python finds the highest purchase value that fits both limits. Each lot uses full pallet spaces rounded up, with two crew minutes per space plus rack travel.</p>
    <h3>Check the floor</h3><p>The layout, handling rates and humidity limits are illustrative. Confirm rack readings before using the sheet. The value shown is the cost of the selected stock.</p>`,
  );
}
function finder() {
  page.innerHTML = `<div class="heading"><h1>Lot finder</h1><p>Pick the earliest expiry with more than 21 days left on ship day.</p></div>
    <section class="card lookup"><div class="row">
    <label>Item<select id="item">${[...supply]
      .sort()
      .map(
        ([sku, name]) =>
          `<option value="${sku}" ${sku === "PART002" ? "selected" : ""}>${sku} · ${name}</option>`,
      )
      .join("")}</select></label>
    <label>Ship date<input type="date" id="day" value="${board.day}" max="9999-12-10"></label></div>
    <div id="pick" aria-live="polite"></div></section>`;
  let token = 0;
  async function lookup() {
    const result = $("#pick"),
      sku = $("#item").value,
      day = $("#day").value;
    const request = ++token;
    if (!day) {
      result.textContent = "Enter a ship date.";
      return;
    }
    result.textContent = "Checking lots…";
    try {
      const path = "/api/lots/" + sku + "?day=" + day;
      const { lot } = await get(path);
      if (request !== token) return;
      result.innerHTML =
        (lot
          ? `<div class="result"><small>Pick from ${lot.bin}</small><strong>${lot.name}</strong><span>${fmt(lot.qty)} units · Expires ${date(lot.expiry)}</span><p>Lot ${lot.id}</p></div>`
          : "<h3>No sellable lots for this date.</h3>") +
        (replayOnly
          ? ""
          : `<a target="_blank" rel="noopener" href="${path}">View IRIS API response ↗</a>`);
    } catch (e) {
      if (request === token) result.textContent = e.message;
    }
  }
  $("#day").onchange = $("#item").onchange = lookup;
  lookup();
}
function suppliers() {
  page.innerHTML = `<div class="heading"><h1>Supplier on-time delivery</h1><p>Orders received in full by the requested date · Through Dec 11, 2026</p></div>
    <section class="card vendors"><h2>${board.onTime.toFixed(1)}% on time</h2><p>SCO Business KPI · DryOnTime</p>
    ${board.suppliers.map((s) => `<div class="vendor"><div><strong>${s.name}</strong><small>${s.met} of ${s.due} orders on time · ${s.due - s.met} missed</small></div><div class="bar"><i style="width:${s.rate}%"></i></div><b>${s.rate}%</b></div>`).join("")}</section>`;
}
const widgets = {
  humidity: "Outdoor humidity",
  moves: "Dry room moves",
  suppliers: "Supplier deadlines",
};
const layouts = {
  "Shift lead": ["humidity", "moves", "suppliers"],
  "Floor crew": ["moves", "humidity"],
  Purchasing: ["suppliers", "moves"],
};
let audience = "Shift lead";

function briefing() {
  const key = "dryshift.briefing." + audience;
  const order =
    JSON.parse(localStorage.getItem(key)) || layouts[audience].slice();
  const weather = board.weather;
  const sections = {
    humidity: `<p>DryPeakRH · ${weather.peak}% peak · Alert at ${weather.threshold}% · ${weather.issue || "No open issue"}</p>
      ${humidityChart(weather)}
      <small>NWS · ${date(weather.hours[0][0])} · Eastern time · ${weather.mode === "live" ? "Live forecast" : "Monday replay"}</small>`,
    moves: `<p>${money(sum(selected, "cents"))} at purchase cost · ${sum(selected, "slots")} of ${board.slots} spaces · ${sum(selected, "minutes")} of ${board.minutes} min</p>
      ${selected.map((l) => `<div class="brief-line"><code>${l.bin}</code><span>${short(l.name)} · ${fmt(l.qty)} units<small>${l.sku} · Lot ${l.id}</small></span><b>${l.minutes} min</b></div>`).join("") || "<p>No moves in this plan.</p>"}
      <small>Simulated rack conditions and handling times · Verify on site before moving.</small>`,
    suppliers: `<p>DryOnTime · ${board.onTime.toFixed(1)}% received in full by the requested date through Dec 11</p>
      ${board.suppliers.map((s) => `<div class="brief-line"><span>${s.name}</span><small>${s.due - s.met} missed of ${s.due}</small><b>${s.rate}%</b></div>`).join("")}`,
  };
  page.innerHTML = `<div class="heading"><h1>Shift briefing</h1><p>Choose and order the IRIS BI and move plan widgets for each team.</p></div>
    <div class="briefing">
      <aside class="card">
        <label>Report for<select id="team">${Object.keys(layouts)
          .map(
            (name) =>
              `<option ${name === audience ? "selected" : ""}>${name}</option>`,
          )
          .join("")}</select></label>
        ${Object.entries(widgets)
          .map(
            ([id, name]) =>
              `<label class="include"><input type="checkbox" value="${id}" ${order.includes(id) ? "checked" : ""} ${order.length === 1 && order.includes(id) ? "disabled" : ""}>${name}</label>`,
          )
          .join("")}
        <button id="pdf" class="primary">${icon("print")} Print or save PDF</button>
        <p>Choose Save as PDF in the print dialog. This browser remembers each layout.</p>
      </aside>
      <article class="card">
        <div class="row"><h2>DryShift · ${audience}</h2><small>Harrisburg, PA · ${date(board.day)}</small></div>
        ${order
          .map(
            (
              id,
              index,
            ) => `<section><div class="row"><h3>${widgets[id]}</h3><div class="actions">
          <button data-index="${index}" data-by="-1" aria-label="Move ${widgets[id]} up" ${index === 0 ? "disabled" : ""}>↑</button>
          <button data-index="${index}" data-by="1" aria-label="Move ${widgets[id]} down" ${index === order.length - 1 ? "disabled" : ""}>↓</button>
        </div></div>${sections[id]}</section>`,
          )
          .join("")}
      </article>
    </div>`;
  $("#team").onchange = (event) => {
    audience = event.target.value;
    briefing();
  };
  function save(next) {
    localStorage.setItem(key, JSON.stringify(next));
    briefing();
  }
  page.querySelectorAll(".include input").forEach((input) => {
    input.onchange = () =>
      save(
        input.checked
          ? [...order, input.value]
          : order.filter((id) => id !== input.value),
      );
  });
  page.querySelectorAll("[data-by]").forEach((button) => {
    button.onclick = () => {
      const i = Number(button.dataset.index);
      const j = i + Number(button.dataset.by);
      [order[i], order[j]] = [order[j], order[i]];
      save(order);
    };
  });
  $("#pdf").onclick = () => window.print();
  paintIcons();
}

function render() {
  if (!board) return;
  const routes = new Map([
    ["floor", dashboard],
    ["lots", finder],
    ["suppliers", suppliers],
    ["briefing", briefing],
  ]);
  const hash = location.hash.slice(1);
  const section = routes.has(hash) ? hash : "floor";
  document
    .querySelectorAll("nav a")
    .forEach((a) => a.classList.toggle("current", a.hash === "#" + section));
  routes.get(section)();
  paintIcons();
}
$("#help").onclick = about;
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) dialog.close();
});
window.addEventListener("hashchange", () => {
  dialog.close();
  render();
  scrollTo(0, 0);
});
paintIcons();
refresh();
