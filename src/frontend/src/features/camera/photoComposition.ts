import type { LayoutOption } from "@/features/studio/api";

export type PhotoFilter = "original" | "warm" | "monochrome";

function applyCellFilter(
  context: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number,
  filter: PhotoFilter,
) {
  if (filter === "original") return;
  const rx = Math.max(0, Math.floor(x));
  const ry = Math.max(0, Math.floor(y));
  const rw = Math.min(context.canvas.width - rx, Math.ceil(width));
  const rh = Math.min(context.canvas.height - ry, Math.ceil(height));
  if (rw <= 0 || rh <= 0) return;

  const imageData = context.getImageData(rx, ry, rw, rh);
  const data = imageData.data;
  for (let i = 0; i < data.length; i += 4) {
    const r = data[i];
    const g = data[i + 1];
    const b = data[i + 2];
    if (filter === "monochrome") {
      const gray = Math.round(0.299 * r + 0.587 * g + 0.114 * b);
      data[i] = gray;
      data[i + 1] = gray;
      data[i + 2] = gray;
    } else if (filter === "warm") {
      data[i] = Math.min(255, Math.round(r * 1.12 + 14));
      data[i + 1] = Math.min(255, Math.round(g * 1.03 + 4));
      data[i + 2] = Math.max(0, Math.round(b * 0.84));
    }
  }
  context.putImageData(imageData, rx, ry);
}

function loadImage(src: string, crossOrigin = false): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    if (crossOrigin) image.crossOrigin = "anonymous";
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("Không thể tải ảnh để tạo bố cục."));
    image.src = src;
  });
}

function drawCover(
  context: CanvasRenderingContext2D,
  image: HTMLImageElement,
  x: number,
  y: number,
  width: number,
  height: number,
) {
  const scale = Math.max(width / image.naturalWidth, height / image.naturalHeight);
  const sourceWidth = width / scale;
  const sourceHeight = height / scale;
  const sourceX = (image.naturalWidth - sourceWidth) / 2;
  const sourceY = (image.naturalHeight - sourceHeight) / 2;
  context.drawImage(
    image,
    sourceX,
    sourceY,
    sourceWidth,
    sourceHeight,
    x,
    y,
    width,
    height,
  );
}

export async function composePhoto(
  shots: string[],
  layout: LayoutOption,
  frameUrl: string | null,
  filter: PhotoFilter,
): Promise<string> {
  if (shots.length !== layout.capture_count) {
    throw new Error(`Bố cục ${layout.name} cần ${layout.capture_count} ảnh.`);
  }

  const images = await Promise.all(shots.map((shot) => loadImage(shot)));
  const canvas = document.createElement("canvas");
  canvas.width = layout.width;
  canvas.height = layout.height;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Trình duyệt không thể tạo ảnh chỉnh sửa.");

  context.fillStyle = layout.id === "polaroid" ? "#fffaf0" : "#ffffff";
  context.fillRect(0, 0, canvas.width, canvas.height);

  const gap = layout.id === "polaroid" ? 0 : Math.round(Math.min(canvas.width, canvas.height) * 0.012);
  const padding = layout.id === "polaroid" ? Math.round(canvas.width * 0.07) : gap;
  const cellWidth = (canvas.width - padding * 2 - gap * (layout.columns - 1)) / layout.columns;
  const availableHeight = layout.height - padding * 2 - gap * (layout.rows - 1);
  const cellHeight = (availableHeight - (layout.id === "polaroid" ? padding * 1.8 : 0)) / layout.rows;

  images.forEach((image, index) => {
    const column = index % layout.columns;
    const row = Math.floor(index / layout.columns);
    const x = padding + column * (cellWidth + gap);
    const y = padding + row * (cellHeight + gap);
    drawCover(context, image, x, y, cellWidth, cellHeight);
    applyCellFilter(context, x, y, cellWidth, cellHeight, filter);
  });

  if (frameUrl) {
    const frame = await loadImage(frameUrl, true);
    context.drawImage(frame, 0, 0, canvas.width, canvas.height);
  }

  try {
    return canvas.toDataURL("image/jpeg", 0.92);
  } catch {
    throw new Error("Không thể xuất ảnh. Hãy thử khung ảnh khác hoặc bỏ khung.");
  }
}
