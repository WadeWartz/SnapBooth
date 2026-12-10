import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { GuestJoin } from "@/features/join/api";

export interface GuestSession {
  token: string;
  eventCode?: string;
  nickname: string;
  localNickname?: string;
  photoIds?: string[];
  expiresAt: number;
}

interface GuestState {
  sessions: Record<string, GuestSession>;
  remember: (joined: GuestJoin) => void;
  setLocalNickname: (eventId: string, token: string, nickname: string) => void;
  rememberPhoto: (eventId: string, token: string, photoId: string) => void;
  forget: (eventId: string, token: string) => void;
}

export const useGuestStore = create<GuestState>()(persist((set) => ({
  sessions: {},
  remember: (joined) => set(({ sessions }) => ({
    sessions: {
      ...Object.fromEntries(Object.entries(sessions).filter(([, session]) => session.expiresAt > Date.now())),
      [joined.event.id]: {
        token: joined.access_token, eventCode: joined.event.event_code, nickname: joined.guest.nickname,
        expiresAt: Date.now() + joined.expires_in * 1000,
      },
    },
  })),
  setLocalNickname: (eventId, token, nickname) => set((state) => {
    const session = state.sessions[eventId];
    if (!session || session.token !== token || session.expiresAt <= Date.now()) return state;
    return { sessions: { ...state.sessions, [eventId]: { ...session, localNickname: nickname } } };
  }),
  rememberPhoto: (eventId, token, photoId) => set(state => {
    const session = state.sessions[eventId];
    if (!session || session.token !== token) return state;
    const photoIds = [...new Set([...(session.photoIds ?? []), photoId])];
    return { sessions: { ...state.sessions, [eventId]: { ...session, photoIds } } };
  }),
  forget: (eventId, token) => set(({ sessions }) => {
    if (sessions[eventId]?.token !== token) return { sessions };
    const remaining = { ...sessions };
    delete remaining[eventId];
    return { sessions: remaining };
  }),
}), { name: "snapbooth-guest-sessions", storage: createJSONStorage(() => sessionStorage) }));
