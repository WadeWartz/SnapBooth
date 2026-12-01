import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Search } from "lucide-react";

type Asset = { id: string; name: string; file_url: string; preview_url?: string; tags?: { theme?: string[] } };
const motifs = [
  ["Pink Flower","🌸","Flower"], ["Love Heart","💗","Wedding"], ["Sparkles","✨","Cute"],
  ["Daisy","🌼","Flower"], ["Butterfly","🦋","Cute"], ["Ribbon","🎀","Wedding"],
];
function stickerSamples(): Asset[] {
  return motifs.map(([name, symbol, theme]) => {
    const tile = document.createElement("canvas");
    tile.width = tile.height = 160;
    const ctx = tile.getContext("2d")!;
    ctx.font = '112px "Segoe UI Emoji", "Apple Color Emoji", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(symbol,80,86);
    return { id: name, name, file_url: tile.toDataURL(), tags: { theme: [theme] } };
  });
}

// The development seed references sample images in Cloudinary's demo account.
const seedFiles = ["frames/vintage_polaroid", "frames/cyberpunk_neon", "stickers/party_hat", "stickers/sparkles"];
function resolveSeedAsset(asset: Asset): Asset {
  const sample = seedFiles.find(file => asset.file_url ===
    "https://res.cloudinary.com/demo/image/upload/snapbooth/" + file + ".png");
  if (!sample) return asset;
  const url = import.meta.env.BASE_URL + "booth-assets/" + sample.split("/")[1] + ".png";
  return { ...asset, file_url: url, preview_url: url };
}

export default function AssetPicker({ type, disabled, onPick }: {
  type: "frame" | "sticker"; disabled: boolean; onPick: (asset: Asset) => void;
}) {
  const [query, setQuery] = useState("");
  const [theme, setTheme] = useState("");
  const [samples] = useState(() => type === "sticker" ? stickerSamples() : []);
  const [retry, setRetry] = useState(0);
  const [items, setItems] = useState<Asset[]>([]);
  const [status, setStatus] = useState("loading");
  useEffect(() => {
    const controller = new AbortController();
    setStatus("loading");
    const base = String(api.defaults.baseURL).replace(/\/$/, "");
    const path = base.endsWith("/v1") ? "/assets" : "/v1/assets";
    async function load() {
      const assets: Asset[] = [];
      for (let page = 1; ; page++) {
        const { data } = await api.get(path, { params: { type, page, limit: 200 }, signal: controller.signal });
        assets.push(...data.data.items.map(resolveSeedAsset));
        if (!data.data.items.length || assets.length >= data.data.total) break;
      }
      if (!controller.signal.aborted) { setItems(assets); setStatus("ready"); }
    }
    load().catch(() => { if (!controller.signal.aborted) setStatus("error"); });
    return () => controller.abort();
  }, [type, retry]);
  const all = [...samples.map(s => items.find(a => a.name === s.name) ?? s), ...items.filter(a => !samples.some(s => s.name === a.name))];
  const themes = [...new Set(all.flatMap(a => a.tags?.theme ?? []))];
  const visible = all.filter(a => (!theme || a.tags?.theme?.includes(theme)) && a.name.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()));
  return <><label className="asset-search"><Search size={14}/><input aria-label="Tìm trong thư viện" placeholder={type === "frame" ? "Tìm kiếm khung…" : "Tìm kiếm sticker…"} value={query} onChange={e => setQuery(e.target.value)}/></label>
    <div className="theme-chips">{["",...themes].map(tag => <button key={tag} aria-pressed={tag === theme} onClick={() => setTheme(tag)}>{tag || "Tất cả"}</button>)}</div>
    <div className="asset-grid">{visible.map(asset => <button key={asset.id} disabled={disabled} onClick={() => onPick(asset)}>
    <img src={asset.preview_url || asset.file_url} alt="" loading="lazy"/><strong>{asset.name}</strong><small>{type === "frame" ? "Frame" : "Sticker"}</small>
  </button>)}</div>{!visible.length && status === "ready" && <p>Không tìm thấy tài nguyên.</p>}
    {status === "loading" && <small role="status">Đang tải thư viện…</small>}
    {status === "error" && <small role="status">Không tải được thư viện sự kiện. <button onClick={() => setRetry(retry + 1)}>Thử lại</button></small>}</>;
}
