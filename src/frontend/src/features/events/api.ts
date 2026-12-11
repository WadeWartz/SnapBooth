import { api } from "@/lib/api";
import type { components } from "@/types/event-contract";

type Schemas = components["schemas"];
export type DashboardEvent = Schemas["EventRead"];
export type EventUpdate = Schemas["EventUpdateRequest"];
export type EventStatus = DashboardEvent["status"];
type EventPageData = Schemas["EventListResponse"];

export const statusLabels: Record<EventStatus, string> = {
  draft: "Bản nháp",
  active: "Đang hoạt động",
  locked: "Đã khóa",
  archived: "Đã lưu trữ",
};

const eventsPath = api.defaults.baseURL?.replace(/\/$/, "").endsWith("/v1")
  ? "/events"
  : "/v1/events";

export async function listEvents(page: number, signal: AbortSignal) {
  const { data } = await api.get<{ data: EventPageData }>(eventsPath, { params: { page }, signal });
  return data.data;
}

export async function createEvent({ title, description }: Pick<Schemas["EventCreateRequest"], "title" | "description">) {
  const { data } = await api.post<{ data: DashboardEvent }>(eventsPath, {
    title,
    description: description || null,
  });
  return data.data;
}

export async function getEvent(id: string, signal: AbortSignal) {
  const { data } = await api.get<{ data: DashboardEvent }>(`${eventsPath}/${id}`, { signal });
  return data.data;
}

export async function updateEvent(id: string, changes: EventUpdate) {
  const { data } = await api.patch<{ data: DashboardEvent }>(`${eventsPath}/${id}`, changes);
  return data.data;
}

export async function changeStatus(id: string, status: EventStatus) {
  const { data } = await api.patch<{ data: DashboardEvent }>(`${eventsPath}/${id}/status`, { status });
  return data.data;
}

export async function regenerateEventQr(id: string) {
  const { data } = await api.post<{ data: DashboardEvent }>(`${eventsPath}/${id}/qr`);
  return data.data;
}

export async function deleteEvent(id: string) {
  const { data } = await api.delete<{ data: { id: string; deleted: boolean } }>(`${eventsPath}/${id}`);
  return data.data;
}
