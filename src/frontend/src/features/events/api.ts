import { api } from "@/lib/api";

export type EventStatus = "draft" | "active" | "locked" | "archived";
export type AllowedLayout = "1x4" | "2x2" | "polaroid" | "single";

export interface HostEvent {
  id: string;
  host_id: string;
  title: string;
  description: string | null;
  event_code: string;
  qr_code_url: string;
  status: EventStatus;
  is_moderated: boolean;
  countdown_sec: number;
  allowed_layouts: AllowedLayout[];
  start_time: string | null;
  end_time: string | null;
  created_at: string;
  updated_at: string;
  guest_count: number;
  photo_count: number;
}

export interface CreateEventPayload {
  title: string;
  description?: string;
  status?: EventStatus;
  is_moderated?: boolean;
  countdown_sec?: 3 | 5 | 10;
  allowed_layouts?: AllowedLayout[];
}

export interface PublicEvent {
  id: string;
  title: string;
  description: string | null;
  event_code: string;
  status: EventStatus;
  is_moderated: boolean;
  countdown_sec: number;
  allowed_layouts: AllowedLayout[];
  start_time: string | null;
  end_time: string | null;
  is_accepting_guests: boolean;
}

export interface GuestSessionInfo {
  token: string;
  sessionId: string;
  eventId: string;
  eventCode: string;
  nickname: string;
}

function eventPath(suffix = "") {
  const versioned = api.defaults.baseURL?.replace(/\/$/, "").endsWith("/v1");
  return versioned ? `/events${suffix}` : `/v1/events${suffix}`;
}

export async function listHostEvents(page = 1, size = 50): Promise<HostEvent[]> {
  const { data } = await api.get<{ data: { items: HostEvent[] } }>(eventPath(), {
    params: { page, size },
  });
  return data.data?.items ?? [];
}

export async function createHostEvent(payload: CreateEventPayload): Promise<HostEvent> {
  const { data } = await api.post<{ data: HostEvent }>(eventPath(), payload);
  return data.data;
}

export async function updateHostEventStatus(eventId: string, status: EventStatus): Promise<HostEvent> {
  const { data } = await api.patch<{ data: HostEvent }>(eventPath(`/${eventId}/status`), { status });
  return data.data;
}

export async function regenerateEventQr(eventId: string): Promise<HostEvent> {
  const { data } = await api.post<{ data: HostEvent }>(eventPath(`/${eventId}/qr`));
  return data.data;
}

export async function deleteHostEvent(eventId: string): Promise<void> {
  await api.delete(eventPath(`/${eventId}`));
}

export async function getPublicEventByCode(eventCode: string): Promise<PublicEvent> {
  const { data } = await api.get<{ data: PublicEvent }>(
    eventPath(`/code/${encodeURIComponent(eventCode.trim().toUpperCase())}`),
  );
  return data.data;
}

export async function joinEventAsGuest(eventCode: string, displayName: string): Promise<GuestSessionInfo> {
  const normalizedCode = eventCode.trim().toUpperCase();
  const { data } = await api.post<{
    data: {
      access_token: string;
      session_id: string;
      guest: { guest_id: string; event_id: string; nickname: string };
      event: PublicEvent;
    };
  }>(eventPath(`/code/${encodeURIComponent(normalizedCode)}/join`), {
    display_name: displayName.trim() || undefined,
  });

  const payload = data.data;
  const session: GuestSessionInfo = {
    token: payload.access_token,
    sessionId: payload.session_id,
    eventId: payload.event.id,
    eventCode: payload.event.event_code,
    nickname: payload.guest.nickname,
  };
  saveGuestSession(session);
  return session;
}

const GUEST_KEY_PREFIX = "snapbooth-guest-";

export function loadGuestSession(eventCode: string): GuestSessionInfo | null {
  try {
    const raw = sessionStorage.getItem(`${GUEST_KEY_PREFIX}${eventCode.trim().toUpperCase()}`);
    return raw ? (JSON.parse(raw) as GuestSessionInfo) : null;
  } catch {
    return null;
  }
}

export function saveGuestSession(session: GuestSessionInfo): void {
  try {
    sessionStorage.setItem(`${GUEST_KEY_PREFIX}${session.eventCode.toUpperCase()}`, JSON.stringify(session));
  } catch {
    /* ignore storage restrictions */
  }
}
