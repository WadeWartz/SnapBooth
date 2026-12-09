import { guestApi } from "@/features/join/api";
import type { LayoutId } from "@/features/studio/api";

export interface SavePhotoPayload {
  guestToken: string;
  imageData: string;
  layoutType: LayoutId;
  canvasMetadata: {
    frame_id: string | null;
    filter: "original" | "warm" | "monochrome";
  };
}

export interface PhotoItem {
  id: string;
  event_id: string;
  public_id: string;
  uploader_name: string;
  image_url: string;
  thumbnail_url: string;
  layout_type: LayoutId;
  status: string;
  created_at: string;
  canvas_metadata: SavePhotoPayload["canvasMetadata"] | null;
}

/**
 * Upload and persist a captured photo into the PostgreSQL database.
 */
export async function uploadPhoto(payload: SavePhotoPayload): Promise<PhotoItem> {
  const { default: imageCompression } = await import("browser-image-compression");
  const file = await imageCompression.getFilefromDataUrl(payload.imageData, "snapbooth.jpg");
  const compressed = await imageCompression(file, { maxSizeMB: 4.8, useWebWorker: false, initialQuality: 0.95 });
  const form = new FormData();
  form.append("file", compressed, "snapbooth.jpg");
  form.append("layout_type", payload.layoutType);
  form.append("canvas_metadata", JSON.stringify(payload.canvasMetadata));
  const response = await guestApi.post<{ data: PhotoItem }>("/photos/upload", form, {
    headers: { Authorization: `Bearer ${payload.guestToken}` },
  });
  return response.data.data;
}

/**
 * Fetch all photos belonging to an event.
 */
export async function fetchEventPhotos(eventIdentifier: string): Promise<PhotoItem[]> {
  const response = await guestApi.get(`/photos/event/${encodeURIComponent(eventIdentifier)}`);
  const data = response.data.data ?? response.data;
  return Array.isArray(data) ? data : [];
}
