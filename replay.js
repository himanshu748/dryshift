// The hosted replay has no database connection. Only the exported shift is available.
const snapshot = fetch("./monday.json").then((response) => {
  if (!response.ok)
    throw new Error("Could not load the Monday replay. Reload to retry.");
  return response.json();
});

export async function replay(path) {
  const { board, plans } = await snapshot;
  const url = new URL(path, location.href);
  const parameters = url.searchParams;
  if (url.pathname === "/api/board") {
    const slots = Number(parameters.get("slots"));
    const minutes = Number(parameters.get("minutes"));
    const [selected, baseline] = plans[slots][minutes];
    const ids = (indices) => indices.map((index) => board.lots[index].id);
    return {
      ...board,
      slots,
      minutes,
      selected: ids(selected),
      baseline: ids(baseline),
    };
  }
  if (url.pathname.startsWith("/api/lots/")) {
    const sku = url.pathname.split("/").pop();
    const cutoff = Date.parse(parameters.get("day")) + 21 * 86400000;
    // IRIS already orders by expiry and UID and removes zero-quantity rows.
    const lot = board.lots.find(
      (row) => row.sku === sku && Date.parse(row.expiry) > cutoff,
    );
    return { lot: lot ?? null };
  }
  throw new Error("Only the Monday replay is available online.");
}
