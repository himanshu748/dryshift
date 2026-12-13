// Project floor coordinates into a cutaway. Each rack face contains 20 real bin positions.
const project = (x, y, z = 0) => [306 + x - y, 70 + (x + y) * 0.423 - z];
const palettes = {
  hold: ["#d3dbe4", "#eaedf3", "#abb7ca"],
  safe: ["#829bc2", "#b0c4df", "#607da5"],
  risk: ["#fa7740", "#ffb176", "#d35021"],
  move: ["#204ff3", "#6a90ff", "#1437ac"],
};

export function drawMap(container, board, focus, inspect) {
  const canvas = container.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  ctx.scale(2, 2);
  function polygon(points, color, stroke, width = 1) {
    ctx.beginPath();
    points.forEach((p, i) => {
      const pos = project(...p);
      if (i) ctx.lineTo(...pos);
      else ctx.moveTo(...pos);
    });
    ctx.closePath();
    if (color) {
      ctx.fillStyle = color;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = width;
      ctx.stroke();
    }
  }
  function plane(x, y, w, d, color, z = 0, stroke) {
    polygon(
      [
        [x, y, z],
        [x + w, y, z],
        [x + w, y + d, z],
        [x, y + d, z],
      ],
      color,
      stroke,
    );
  }
  function box(x, y, z, w, d, h, [front, top, side]) {
    const end = x + w,
      edge = y + d,
      high = z + h;
    polygon(
      [
        [x, edge, z],
        [end, edge, z],
        [end, edge, high],
        [x, edge, high],
      ],
      front,
    );
    polygon(
      [
        [end, y, z],
        [end, edge, z],
        [end, edge, high],
        [end, y, high],
      ],
      side,
    );
    plane(x, y, w, d, top, high);
  }
  const metal = ["#465773", "#73849d", "#283d5f"];
  function rack(code, x, y) {
    const stock = board.lots.filter((lot) => lot.bin.startsWith(code));
    const heading = board.racks[code].label;
    const qty = stock.filter((lot) => lot.exposed).length;
    const active =
      focus && board.lots.some((l) => l.bin === focus && l.bin[0] === code);
    ctx.save();
    if (focus && !active) ctx.globalAlpha = 0.4;
    plane(
      x - 5,
      y - 5,
      150,
      41,
      active ? "#ccdbff" : "#cad2e0",
      1,
      active ? "#2456eb" : "#a9b7c9",
    );
    for (let level = 0; level < 4; level++) {
      const z = 3 + level * 14;
      box(x, y, z, 140, 28, 2, metal);
      for (let col = 0; col < 5; col++) {
        const pos = x + col * 28;
        const bin = code + "-" + String(level * 5 + col + 1).padStart(2, "0");
        const lot = stock.find((lot) => lot.bin === bin);
        if (!lot) continue;
        const state = board.selected.includes(lot.id)
          ? "move"
          : lot.exposed
            ? "risk"
            : lot.eligible
              ? "safe"
              : "hold";
        const colors = palettes[state];
        box(pos + 2, y + 1, z + 2, 24, 26, 11, colors);
        plane(pos + 12, y + 1, 4, 26, "#ffffff6b", z + 13.1);
        polygon(
          [
            [pos + 5, y + 27, z + 5],
            [pos + 11, y + 27, z + 5],
            [pos + 11, y + 27, z + 8],
            [pos + 5, y + 27, z + 8],
          ],
          "#ffffffca",
        );
        if (bin === focus)
          polygon(
            [
              [pos + 1, y + 28, z + 1],
              [pos + 27, y + 28, z + 1],
              [pos + 27, y + 28, z + 14],
              [pos + 1, y + 28, z + 14],
            ],
            null,
            "#ffdc37",
            3,
          );
      }
    }
    for (let i = 0; i <= 5; i++)
      box(x + 28 * i - 1, y + 27, 1, 2, 2, 60, metal);
    box(x + 139, y, 1, 2, 2, 60, metal);
    for (let z = 0; z < 3; z++) box(x + 139, y, z * 20 + 8, 2, 29, 2, metal);
    const [left, top] = project(x + 44, y + 12, 76);
    const button = document.createElement("button");
    button.className = "map-label" + (active ? " active" : "");
    button.style.left = left / 8 + "%";
    button.style.top = top / 4.12 + "%";
    button.title = heading + " · " + qty + " exposed lots";
    button.setAttribute("aria-label", "Rack " + code + " · " + button.title);
    button.innerHTML = code + "<small>" + stock[0].rh + "%</small>";
    button.onclick = () => inspect(code);
    container.append(button);
    ctx.restore();
  }

  ctx.shadowColor = "#2f47622e";
  ctx.shadowBlur = 28;
  ctx.shadowOffsetY = 14;
  box(0, 0, 0, 472, 282, 7, ["#afbacb", "#f2f5fa", "#9baac0"]);
  ctx.shadowColor = "transparent";
  plane(0, 0, 472, 282, "#e5eaf1", 7, "#c4d0e1");
  for (let k = 0; k < 472; k += 24) plane(k, 0, 0.7, 282, "#d5dde9", 7);
  for (let k = 0; k < 282; k += 24) plane(0, k, 472, 0.7, "#d5dde9", 7);
  for (let k = 14; k < 369; k += 20)
    for (const lane of [78, 163, 248]) plane(k, lane, 11, 2, "white", 7);
  for (let k = 0; k < 275; k += 17) plane(376, k, 2, 9, "#fff", 7);
  // White dock barriers and bollards around the staging lanes.
  for (let k = 5; k < 458; k += 46)
    box(k, 1, 7, 40, 4, 9, ["#bec9d8", "#ffffff", "#a0adc2"]);
  for (let k = 10; k < 280; k += 30)
    box(2, k, 7, 4, 4, 12, ["#f8a831", "#ffc251", "#d98022"]);
  plane(388, 24, 70, 230, "#cfddff", 7, "#8eaaf7");
  for (let i = 0; i < 5; i++) {
    for (let j = 0; j < 4; j++) {
      const x = 393 + j * 15,
        y = 30 + i * 44;
      plane(x, y, 13, 39, "#eaf1ff", 7, "#b5cafa");
    }
  }
  const [dx, dy] = project(423, 140, 7);
  ctx.save();
  ctx.translate(dx, dy);
  ctx.rotate(-0.4);
  ctx.fillStyle = "#214aba";
  ctx.font = "bold 15px Geist, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("DRY ROOM", 0, 4);
  ctx.restore();
  for (let row = 0; row < 3; row++) {
    for (let col = 0; col < 2; col++) {
      rack("ABCDEF"[row * 2 + col], 26 + col * 184, 24 + row * 85);
    }
  }
}
