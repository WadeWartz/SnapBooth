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

interface AdminPage<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

interface BackendOverview {
  total_hosts: number;
  live_events: number;
  total_photos: number;
  pending_reports: number;
}

interface BackendLiveEvent {
  id: string;
  title: string;
  event_code?: string;
  status: string;
  start_time: string | null;
  end_time: string | null;
  host_id: string;
  host_full_name: string;
  guest_count?: number;
  photo_count?: number;
}

interface BackendHostItem {
  id: string;
  full_name: string;
  email: string;
  created_at: string;
  event_count: number;
  status: "active" | "banned";
}

interface BackendPhotoItem {
  id: string;
  event_id: string;
  event_title: string;
  event_code?: string;
  uploader_name: string;
  status: PhotoStatus;
  created_at: string;
  image_url: string;
  thumbnail_url: string;
}

interface BackendReportItem {
  id: string;
  reporter_name: string;
  reason: string;
  status: "pending" | "reviewed" | "dismissed";
  created_at: string;
  event_id: string;
  event_title: string;
  event_code?: string;
  photo: {
    id: string;
    uploader_name: string;
    status: PhotoStatus;
    image_url: string;
    thumbnail_url: string;
  } | null;
}

export async function getAdminOverview(): Promise<AdminOverview> {
  const { data } = await api.get<{ data: BackendOverview }>("/admin/overview");
  const raw = data.data;
  return {
    host_count: raw.total_hosts,
    active_event_count: raw.live_events,
    photo_count: raw.total_photos,
    pending_report_count: raw.pending_reports,
    content_safety_status: raw.pending_reports > 0 ? "attention_required" : "clear",
  };
}

export async function getLiveEvents(): Promise<LiveEvent[]> {
  const { data } = await api.get<{ data: AdminPage<BackendLiveEvent> }>("/admin/events/live", {
    params: { page: 1, size: 50 },
  });
  return data.data.items.map((item) => ({
    id: item.id,
    title: item.title,
    event_code: item.event_code ?? "",
    host_name: item.host_full_name,
    guest_count: item.guest_count ?? 0,
    photo_count: item.photo_count ?? 0,
    created_at: item.start_time ?? "",
  }));
}

export async function getAdminPhotos(status: PhotoStatus = "pending"): Promise<AdminPhoto[]> {
  const { data } = await api.get<{ data: AdminPage<BackendPhotoItem> }>("/admin/photos", {
    params: { status, page: 1, size: 50 },
  });
  return data.data.items.map((item) => ({
    id: item.id,
    event_id: item.event_id,
    event_title: item.event_title,
    event_code: item.event_code ?? "",
    uploader_name: item.uploader_name,
    image_url: item.image_url,
    thumbnail_url: item.thumbnail_url,
    status: item.status,
    created_at: item.created_at,
  }));
}

export async function getAdminReports(
  status: AdminReport["status"] = "pending",
): Promise<AdminReport[]> {
  const { data } = await api.get<{ data: AdminPage<BackendReportItem> }>("/admin/reports", {
    params: { status, page: 1, size: 50 },
  });
  return data.data.items.map((item) => ({
    id: item.id,
    photo_id: item.photo?.id ?? "",
    photo_url: item.photo?.thumbnail_url ?? item.photo?.image_url ?? "",
    event_title: item.event_title,
    event_code: item.event_code ?? "",
    reporter_name: item.reporter_name,
    reason: item.reason,
    status: item.status,
    created_at: item.created_at,
  }));
}

export async function getHosts(
  query: string,
  status: "all" | "active" | "suspended",
): Promise<HostAccount[]> {
  const backendStatus = status === "suspended" ? "banned" : status;
  const params: Record<string, string | number> = {
    status: backendStatus,
    page: 1,
    size: 50,
  };
  if (query.trim()) params.search = query.trim();
  const { data } = await api.get<{ data: AdminPage<BackendHostItem> }>("/admin/hosts", { params });
  return data.data.items.map((item) => ({
    id: item.id,
    name: item.full_name,
    email: item.email,
    is_active: item.status === "active",
    created_at: item.created_at,
  }));
}

export async function setHostStatus(hostId: string, isActive: boolean, reason?: string) {
  if (!isActive) {
    const { data } = await api.post<{ data: { id: string; is_active: boolean } }>(
      `/admin/hosts/${hostId}/suspend`,
      { reason: reason?.trim() || "Suspended by administrator" },
    );
    return data.data;
  }
  const { data } = await api.post<{ data: { id: string; is_active: boolean } }>(
    `/admin/hosts/${hostId}/reactivate`,
  );
  return data.data;
}

export async function setAdminPhotoStatus(
  photoId: string,
  status: PhotoStatus,
  currentStatus?: PhotoStatus,
) {
  const action =
    status === "hidden"
      ? "hide"
      : status === "rejected"
        ? "reject"
        : currentStatus === "hidden"
          ? "restore"
          : "approve";
  const { data } = await api.patch<{ data: { id: string; status: PhotoStatus } }>(
    `/admin/photos/${photoId}/moderation`,
    { action },
  );
  return data.data;
}

export async function setReportStatus(reportId: string, status: "reviewed" | "dismissed") {
  const decision = status === "reviewed" ? "accept" : "dismiss";
  const { data } = await api.post<{ data: { id: string; status: "reviewed" | "dismissed" } }>(
    `/admin/reports/${reportId}/resolve`,
    { decision },
  );
  return data.data;
}

export interface AdminEventRecord {
  id: string;
  title: string;
  event_code: string;
  status: "draft" | "active" | "locked" | "archived";
  host_id: string;
  host_full_name: string;
  host_email: string;
  photo_count: number;
  guest_count: number;
  created_at: string;
}

export async function getAdminEvents(
  query: string,
  status: "all" | "draft" | "active" | "locked" | "archived",
): Promise<AdminEventRecord[]> {
  const params: Record<string, string | number> = { status, page: 1, size: 50 };
  if (query.trim()) params.search = query.trim();
  const { data } = await api.get<{ data: AdminPage<AdminEventRecord> }>("/admin/events", { params });
  return data.data.items;
}

export async function deleteAdminEvent(eventId: string, reason?: string) {
  const params = reason?.trim() ? { reason: reason.trim() } : undefined;
  const { data } = await api.delete<{ data: { id: string; deleted: boolean } }>(
    `/admin/events/${eventId}`,
    { params },
  );
  return data.data;
}
