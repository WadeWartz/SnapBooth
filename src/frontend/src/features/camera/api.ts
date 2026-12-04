import { api } from "@/lib/api";
import type { LayoutId } from "@/features/studio/api";

export interface SavePhotoPayload {
  eventCode?: string;
  eventId?: string;
  uploaderName: string;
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
  const response = await api.post("/photos", {
    event_code: payload.eventCode,
    event_id: payload.eventId,
    uploader_name: payload.uploaderName,
    image_data: payload.imageData,
    layout_type: payload.layoutType,
    canvas_metadata: payload.canvasMetadata,
  });
  const data = response.data.data ?? response.data;
  return data;
}

/**
 * Fetch all photos belonging to an event.
 */
export async function fetchEventPhotos(eventIdentifier: string): Promise<PhotoItem[]> {
  const response = await api.get(`/photos/event/${encodeURIComponent(eventIdentifier)}`);
  const data = response.data.data ?? response.data;
  return Array.isArray(data) ? data : [];
}
