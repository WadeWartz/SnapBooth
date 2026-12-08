import axios from "axios";
import { api } from "@/lib/api";
import type { LayoutId } from "@/features/studio/api";

export interface SavePhotoPayload {
  eventCode?: string;
  eventId?: string;
  guestSessionId?: string;
  guestToken: string;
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

export type DownloadOperationState = "queued" | "preparing" | "ready" | "failed";

export interface AlbumDownloadFailure {
  code: string;
  message: string;
}

export interface AlbumDownloadOperation {
  operation_id: string;
  event_id: string;
  state: DownloadOperationState;
  processed_photos: number;
  total_photos: number;
  state_transitions: DownloadOperationState[];
  partial: boolean;
  skipped_photos: number;
  download_url?: string | null;
  failure?: AlbumDownloadFailure | null;
}

function parseFilenameFromDisposition(disposition: string | undefined, fallback: string): string {
  if (!disposition) return fallback;
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;\s]+)/i);
  if (utf8Match?.[1]) {
    try {
      return decodeURIComponent(utf8Match[1]);
    } catch {
      return utf8Match[1];
    }
  }
  const plainMatch = disposition.match(/filename="?([^";\r\n]+)"?/i);
  return plainMatch?.[1]?.trim() || fallback;
}

function triggerBlobDownload(blob: Blob, filename: string): void {
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}

async function normalizeBlobAxiosError(err: unknown): Promise<never> {
  if (axios.isAxiosError(err) && err.response?.data instanceof Blob) {
    try {
      const text = await err.response.data.text();
      const parsed = JSON.parse(text) as { message?: string; detail?: string };
      const message = parsed.message || parsed.detail;
      if (message) {
        throw new Error(message);
      }
    } catch (inner) {
      if (inner instanceof Error && inner.message && !(inner instanceof SyntaxError)) {
        throw inner;
      }
    }
  }
  throw err;
}

/**
 * Upload and persist a captured photo into the PostgreSQL database using a Guest JWT.
 */
export async function uploadPhoto(payload: SavePhotoPayload): Promise<PhotoItem> {
  const response = await api.post(
    "/photos",
    {
      event_code: payload.eventCode,
      event_id: payload.eventId,
      guest_session_id: payload.guestSessionId,
      uploader_name: payload.uploaderName,
      image_data: payload.imageData,
      layout_type: payload.layoutType,
      canvas_metadata: payload.canvasMetadata,
    },
    {
      headers: {
        Authorization: `Bearer ${payload.guestToken}`,
      },
    },
  );
  const data = response.data.data ?? response.data;
  return data;
}

/**
 * Fetch all photos belonging to an event (authorized via Guest token or logged-in Host token).
 */
export async function fetchEventPhotos(eventIdentifier: string, guestToken?: string): Promise<PhotoItem[]> {
  const response = await api.get(
    `/photos/event/${encodeURIComponent(eventIdentifier)}`,
    guestToken
      ? {
          headers: {
            Authorization: `Bearer ${guestToken}`,
          },
        }
      : undefined,
  );
  const data = response.data.data ?? response.data;
  return Array.isArray(data) ? data : [];
}

/**
 * Soft-delete an event photo (authorized via Guest token or owning Host token).
 */
export async function deletePhoto(photoId: string, guestToken?: string): Promise<void> {
  await api.delete(
    `/photos/${encodeURIComponent(photoId)}`,
    guestToken
      ? {
          headers: {
            Authorization: `Bearer ${guestToken}`,
          },
        }
      : undefined,
  );
}

/**
 * Download an individual approved photo via Backend Feature 009 API.
 */
export async function downloadIndividualPhoto(photoId: string, guestToken?: string): Promise<void> {
  try {
    const response = await api.get<Blob>(`/photos/${encodeURIComponent(photoId)}/download`, {
      responseType: "blob",
      headers: guestToken ? { Authorization: `Bearer ${guestToken}` } : undefined,
    });
    const disposition = response.headers["content-disposition"] as string | undefined;
    const filename = parseFilenameFromDisposition(disposition, `snapbooth-photo-${photoId}.png`);
    triggerBlobDownload(response.data, filename);
  } catch (err) {
    await normalizeBlobAxiosError(err);
  }
}

/**
 * Initiate an asynchronous bulk ZIP archive operation for an event (Host owner only).
 */
export async function createAlbumDownload(eventIdOrCode: string): Promise<AlbumDownloadOperation> {
  const response = await api.post(`/photos/event/${encodeURIComponent(eventIdOrCode)}/downloads`);
  return (response.data.data ?? response.data) as AlbumDownloadOperation;
}

/**
 * Poll the current status of a bulk ZIP download operation (Host owner only).
 */
export async function getAlbumDownloadStatus(operationId: string): Promise<AlbumDownloadOperation> {
  const response = await api.get(`/photos/downloads/${encodeURIComponent(operationId)}`);
  return (response.data.data ?? response.data) as AlbumDownloadOperation;
}

/**
 * Download the generated ZIP archive bytes once the operation reaches the "ready" state.
 */
export async function downloadAlbumArchiveFile(operationId: string, fallbackFilename = "snapbooth-album.zip"): Promise<void> {
  try {
    const response = await api.get<Blob>(`/photos/downloads/${encodeURIComponent(operationId)}/file`, {
      responseType: "blob",
    });
    const disposition = response.headers["content-disposition"] as string | undefined;
    const filename = parseFilenameFromDisposition(disposition, fallbackFilename);
    triggerBlobDownload(response.data, filename);
  } catch (err) {
    await normalizeBlobAxiosError(err);
  }
}

/**
 * Create, poll until ready, and download an event album ZIP archive (Host owner only).
 */
export async function downloadEventAlbumZip(
  eventIdOrCode: string,
  onProgress?: (operation: AlbumDownloadOperation) => void,
): Promise<AlbumDownloadOperation> {
  let operation = await createAlbumDownload(eventIdOrCode);
  onProgress?.(operation);

  while (operation.state === "queued" || operation.state === "preparing") {
    await new Promise((resolve) => setTimeout(resolve, 600));
    operation = await getAlbumDownloadStatus(operation.operation_id);
    onProgress?.(operation);
  }

  if (operation.state === "failed") {
    throw new Error(operation.failure?.message || "Không thể tạo tệp ZIP cho album.");
  }

  await downloadAlbumArchiveFile(operation.operation_id, `snapbooth-album-${eventIdOrCode}.zip`);
  return operation;
}
