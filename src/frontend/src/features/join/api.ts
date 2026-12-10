import axios from "axios";
import { api } from "@/lib/api";
import type { components } from "@/types/event-contract";

type Schemas = components["schemas"];
export type PublicEvent = Schemas["EventPublicRead"];
export type GuestJoin = Schemas["GuestJoinResponse"];

// Guest requests use their own client so a guest 401 never clears a Host login.
const base = api.defaults.baseURL?.replace(/\/$/, "") ?? "/api/v1";
export const guestApi = axios.create({ baseURL: base.endsWith("/v1") ? base : base + "/v1" });

export async function lookupEvent(code: string, signal: AbortSignal) {
  const { data } = await guestApi.get<{ data: PublicEvent }>(`/events/code/${encodeURIComponent(code)}`, { signal });
  return data.data;
}

export async function joinEvent(code: string, nickname: string) {
  const payload: Schemas["GuestJoinRequest"] = { display_name: nickname || null };
  const { data } = await guestApi.post<{ data: GuestJoin }>(`/events/code/${encodeURIComponent(code)}/join`, payload);
  return data.data;
}

export async function updateGuestNickname(token: string, nickname: string) {
  const { data } = await guestApi.patch<{ data: unknown }>("/auth/guest/nickname", { nickname }, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return data.data;
}

export function closedMessage(event: PublicEvent) {
  switch (event.status) {
    case "draft": return "Sự kiện chưa mở cửa.";
    case "locked": return "Chủ sự kiện đã khóa phòng chụp.";
    case "archived": return "Sự kiện đã được lưu trữ.";
  }
  if (event.start_time && Date.parse(event.start_time) > Date.now()) return "Chưa đến giờ bắt đầu sự kiện.";
  if (event.end_time && Date.parse(event.end_time) < Date.now()) return "Sự kiện đã kết thúc.";
  return event.is_accepting_guests ? null : "Phòng chụp hiện chưa nhận khách.";
}
