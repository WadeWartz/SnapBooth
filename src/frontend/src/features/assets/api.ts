import { api } from "@/lib/api";

export type AssetKind = "sticker" | "frame";
export type FrameLayoutType = "1x1" | "2x2" | "1x4";

export interface GraphicAsset {
  id: string;
  name: string;
  type: AssetKind | "filter" | "background";
  file_url: string;
  preview_url: string | null;
  tags: { theme: string[]; mood: string[]; color: string[]; layout?: FrameLayoutType | null };
  is_system: boolean;
  is_active: boolean;
  created_by: string | null;
}

interface AssetList {
  items: GraphicAsset[];
  total: number;
}

export async function listAssets(signal: AbortSignal): Promise<GraphicAsset[]> {
  const assets: GraphicAsset[] = [];
  let page = 1;
  let total = 0;

  do {
    const { data } = await api.get<{ data: AssetList }>("/assets", {
      params: { page, limit: 200 },
      signal,
    });
    assets.push(...data.data.items);
    total = data.data.total;
    page += 1;
  } while (assets.length < total);

  return assets.filter(asset => asset.type === "sticker" || asset.type === "frame");
}

export interface AssetTaxonomy {
  themes: string[];
  moods: string[];
  colors: string[];
}

export const DEFAULT_TAXONOMY: AssetTaxonomy = {
  themes: ["wedding", "graduation", "birthday", "party", "retro", "tet", "corporate", "romantic", "travel"],
  moods: ["fun", "youth", "vibrant", "romantic", "vintage", "classic", "elegant", "cute", "minimal", "glam"],
  colors: ["bright", "pastel", "warm", "gold", "white", "pink", "blue", "neon", "monochrome"],
};

export async function fetchTagTaxonomy(signal?: AbortSignal): Promise<AssetTaxonomy> {
  try {
    const { data } = await api.get<{ data: AssetTaxonomy }>("/ai/tags", { signal });
    const payload = data.data;
    if (payload?.themes?.length) {
      return {
        themes: payload.themes,
        moods: payload.moods ?? DEFAULT_TAXONOMY.moods,
        colors: payload.colors ?? DEFAULT_TAXONOMY.colors,
      };
    }
  } catch {
    // Fallback to canonical taxonomy mirrored from backend ai_service.py
  }
  return DEFAULT_TAXONOMY;
}

export async function uploadAsset(
  file: File,
  name: string,
  type: AssetKind,
  themes: string[],
  moods: string[] = [],
  colors: string[] = [],
  frameLayout?: FrameLayoutType,
  isSystem = false,
) {
  const form = new FormData();
  form.append("file", file);
  form.append("name", name);
  form.append("type", type);
  if (isSystem) {
    form.append("is_system", "true");
  }
  const normalizedThemes = themes.length ? themes : ["Others"];
  const isOthersOnly = normalizedThemes.length === 1 && normalizedThemes[0].toLowerCase() === "others";
  form.append(
    "tags",
    JSON.stringify({
      theme: isOthersOnly ? ["Others"] : normalizedThemes,
      mood: isOthersOnly ? [] : moods,
      color: isOthersOnly ? [] : colors,
      ...(type === "frame" && frameLayout ? { layout: frameLayout } : {}),
    }),
  );
  const { data } = await api.post<{ data: GraphicAsset }>("/assets/upload", form);
  return data.data;
}

export async function deleteAsset(id: string) {
  const { data } = await api.delete<{ data: { id: string; is_active: boolean } }>(`/assets/${id}`);
  return data.data;
}
