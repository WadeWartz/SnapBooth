import { api } from "@/lib/api";

export type AssetKind = "sticker" | "frame";

export interface GraphicAsset {
  id: string;
  name: string;
  type: AssetKind | "filter" | "background";
  file_url: string;
  preview_url: string | null;
  tags: { theme: string[]; mood: string[]; color: string[] };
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

export async function uploadAsset(file: File, name: string, type: AssetKind, themes: string[]) {
  const form = new FormData();
  form.append("file", file);
  form.append("name", name);
  form.append("type", type);
  form.append("tags", JSON.stringify({ theme: themes.length ? themes : ["Others"], mood: [], color: [] }));
  const { data } = await api.post<{ data: GraphicAsset }>("/assets/upload", form);
  return data.data;
}

export async function deleteAsset(id: string) {
  const { data } = await api.delete<{ data: { id: string; is_active: boolean } }>(`/assets/${id}`);
  return data.data;
}
