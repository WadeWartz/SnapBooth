import { api } from "@/lib/api";
import { guestApi } from "@/features/join/api";

export type PhotoStatus = "pending" | "approved" | "rejected" | "hidden";

export interface ModerationPhoto {
  id: string;
  event_id: string;
  uploader_name: string;
  image_url: string;
  thumbnail_url: string;
  status: PhotoStatus;
  created_at: string;
}

export async function reportPhoto(photoId: string, guestToken: string, reason: string) {
  const { data } = await guestApi.post(`/photos/${photoId}/reports`, { reason }, {
    headers: { Authorization: `Bearer ${guestToken}` },
  });
  return data.data;
}

export async function removeGuestPhoto(photoId: string, guestToken: string) {
  const { data } = await guestApi.delete(`/photos/${photoId}`, {
    headers: { Authorization: `Bearer ${guestToken}` },
  });
  return data.data as { id: string; deleted: boolean };
}

export async function removeHostPhoto(photoId: string) {
  const { data } = await api.delete(`/photos/${photoId}`);
  return data.data as { id: string; deleted: boolean };
}

export async function listEventModerationPhotos(eventId: string, status?: PhotoStatus) {
  const { data } = await api.get(`/events/${eventId}/moderation/photos`, { params: status ? { status } : undefined });
  return data.data as ModerationPhoto[];
}

export async function updateEventPhotoStatus(eventId: string, photoId: string, status: PhotoStatus) {
  const { data } = await api.patch(`/events/${eventId}/moderation/photos/${photoId}`, { status });
  return data.data as { id: string; status: PhotoStatus };
}
