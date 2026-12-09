import { api } from "@/lib/api";
import type { PhotoStatus } from "@/features/album/moderationApi";

export interface AdminOverview {
  host_count: number;
  active_event_count: number;
  photo_count: number;
  pending_report_count: number;
  content_safety_status: "clear" | "attention_required";
}

export interface LiveEvent {
  id: string;
  title: string;
  event_code: string;
  host_name: string;
  guest_count: number;
  photo_count: number;
  created_at: string;
}

export interface HostAccount {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface AdminPhoto {
  id: string;
  event_id: string;
  event_title: string;
  event_code: string;
  uploader_name: string;
  image_url: string;
  thumbnail_url: string;
  status: PhotoStatus;
  created_at: string;
}

export interface AdminReport {
  id: string;
  photo_id: string;
  photo_url: string;
  event_title: string;
  event_code: string;
  reporter_name: string;
  reason: string;
  status: "pending" | "reviewed" | "dismissed";
  created_at: string;
}

async function getData<T>(path: string, params?: Record<string, string>) {
  const { data } = await api.get<{ data: T }>(path, { params });
  return data.data;
}

export const getAdminOverview = () => getData<AdminOverview>("/admin/overview");
export const getLiveEvents = () => getData<LiveEvent[]>("/admin/events/live");
export const getAdminPhotos = (status: PhotoStatus | "all" = "pending") =>
  getData<AdminPhoto[]>("/admin/photos", { status });
export const getAdminReports = (status: AdminReport["status"] | "all" = "pending") =>
  getData<AdminReport[]>("/admin/reports", { status });

export async function getHosts(query: string, status: "all" | "active" | "suspended") {
  return getData<HostAccount[]>("/admin/hosts", { q: query, status });
}

export async function setHostStatus(hostId: string, isActive: boolean, reason?: string) {
  const { data } = await api.patch(`/admin/hosts/${hostId}/status`, { is_active: isActive, reason });
  return data.data as { id: string; is_active: boolean };
}

export async function setAdminPhotoStatus(photoId: string, status: PhotoStatus) {
  const { data } = await api.patch(`/admin/photos/${photoId}/moderation`, { status });
  return data.data as { id: string; status: PhotoStatus };
}

export async function setReportStatus(reportId: string, status: "reviewed" | "dismissed") {
  const { data } = await api.patch(`/admin/reports/${reportId}`, { status });
  return data.data as { id: string; status: "reviewed" | "dismissed" };
}
