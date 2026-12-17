export const layouts = {
  strip: { name: "Strip 1×4", cols: 1, rows: 4, footer: 28 },
  grid: { name: "Grid 2×2", cols: 2, rows: 2, footer: 28 },
  single: { name: "Ảnh đơn", cols: 1, rows: 1, footer: 28 },
  polaroid: { name: "Polaroid", cols: 1, rows: 1, footer: 112 },
};
export type Layout = keyof typeof layouts;

export function geometry(layout: Layout) {
  const { cols, rows, footer } = layouts[layout];
  const width = cols * 360 + (cols + 1) * 16;
  const height = rows * 300 + rows * 16 + footer;
  const slots = Array.from({ length: rows * cols }, (_, index) => ({
    left: 16 + (index % cols) * 376,
    top: 16 + Math.floor(index / cols) * 316,
    width: 360, height: 300,
  }));
  return { width, height, slots };
}
