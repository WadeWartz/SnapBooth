import { api } from "@/lib/api";

export type LayoutId = "single" | "2x2" | "1x4" | "polaroid";

export interface LayoutOption {
  id: LayoutId;
  name: string;
  description: string;
  capture_count: number;
  width: number;
  height: number;
  columns: number;
  rows: number;
}

export interface FrameOption {
  id: string;
  name: string;
  file_url: string;
  preview_url: string;
  tags: Record<string, unknown>;
  themes: string[];
  layout?: "1x1" | "2x2" | "1x4" | null;
}

interface ApiListResponse<T> {
  data?: { items?: T[] };
}

export async function fetchLayouts(): Promise<LayoutOption[]> {
  const response = await api.get<ApiListResponse<LayoutOption>>("/layouts");
  return response.data.data?.items ?? [];
}

export async function fetchFrames(): Promise<FrameOption[]> {
  const response = await api.get<ApiListResponse<FrameOption>>("/frames");
  return response.data.data?.items ?? [];
}
