import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { getErrorMessage } from "@/features/auth/api";
import { useAuthStore } from "@/stores/authStore";
import { useGuestStore } from "@/stores/guestStore";
import { Search } from "lucide-react";

type Asset = { id: string; name: string; type?: string; file_url: string; preview_url?: string; tags?: { theme?: string[]; mood?: string[]; color?: string[]; layout?: "1x1" | "2x2" | "1x4" | null } };

// The development seed references sample images in Cloudinary's demo account.
const seedFiles = ["frames/vintage_polaroid", "frames/cyberpunk_neon", "stickers/party_hat", "stickers/sparkles"];
function resolveSeedAsset(asset: Asset): Asset {
  const sample = seedFiles.find(file => asset.file_url ===
    "https://res.cloudinary.com/demo/image/upload/snapbooth/" + file + ".png");
  if (!sample) return asset;
  const url = import.meta.env.BASE_URL + "booth-assets/" + sample.split("/")[1] + ".png";
  return { ...asset, file_url: url, preview_url: url };
}

export default function AssetPicker({ type, disabled, onPick, advisor, onManual, preferredLayout, eventCode }: {
  advisor: boolean; onManual: () => void; type: "frame" | "sticker"; disabled: boolean; onPick: (asset: Asset) => void; preferredLayout?: "1x1" | "2x2" | "1x4"; eventCode?: string;
}) {
  const [query, setQuery] = useState("");
  const [frameLayoutFilter, setFrameLayoutFilter] = useState<"all" | "1x1" | "2x2" | "1x4">(
    type === "frame" && preferredLayout ? preferredLayout : "all",
  );
  const [concept, setConcept] = useState("");
  const [suggestion, setSuggestion] = useState("");
  const [recommendations, setRecommendations] = useState<Asset[]>([]);
  const [conceptTags, setConceptTags] = useState<{ theme: string[]; mood: string[]; color: string[] } | null>(null);
  const [conceptFallback, setConceptFallback] = useState(false);
  const [conceptStatus, setConceptStatus] = useState<"idle" | "loading" | "error" | "ready">("idle");
  const [conceptError, setConceptError] = useState("");
  const [theme, setTheme] = useState("");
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
  const all = items;
  const themes = [...new Set(all.flatMap(a => a.tags?.theme ?? []))];
  const visible = all.filter((a) => {
    if (theme && !a.tags?.theme?.includes(theme)) return false;
    if (type === "frame" && frameLayoutFilter !== "all" && a.tags?.layout && a.tags.layout !== frameLayoutFilter) {
      return false;
    }
    return a.name.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase());
  });
  async function getRecommendations(prompt = concept.trim()) {
    if (prompt.length < 3 || conceptStatus === "loading") return;
    setSuggestion(prompt);
    setConceptStatus("loading");
    setConceptError("");
    setConceptFallback(false);
    setRecommendations([]);
    setConceptTags(null);
    try {
      const base = String(api.defaults.baseURL).replace(/\/$/, "");
      const aiPath = base.endsWith("/v1") ? "/ai/recommend" : "/v1/ai/recommend";
      let authToken = useAuthStore.getState().token;
      if (!authToken && eventCode) {
        const normalized = eventCode.trim().toUpperCase();
        const matched = Object.values(useGuestStore.getState().sessions).find(
          (s) => s.expiresAt > Date.now() && s.eventCode?.toUpperCase() === normalized,
        );
        authToken = matched?.token ?? null;
      }
      const { data } = await api.post(
        aiPath,
        {
          prompt,
          asset_types: ["sticker", "frame"],
          limit: 20,
        },
        authToken ? { headers: { Authorization: `Bearer ${authToken}` } } : undefined,
      );
      const result = data.data as {
        items: Asset[];
        extracted_tags?: { theme?: string[]; mood?: string[]; color?: string[] };
        fallback_used?: boolean;
      };
      setRecommendations((result.items ?? []).map(resolveSeedAsset));
      setConceptTags({
        theme: result.extracted_tags?.theme ?? [],
        mood: result.extracted_tags?.mood ?? [],
        color: result.extracted_tags?.color ?? [],
      });
      setConceptFallback(Boolean(result.fallback_used));
      setConceptStatus("ready");
    } catch (error) {
      setConceptError(getErrorMessage(error));
      setConceptStatus("error");
    }
  }
  const quickPrompts = ["Đám cưới vintage", "Sinh nhật vui tươi", "Tốt nghiệp rực rỡ", "Tiệc tối thanh lịch"];
  return <>{advisor && <section className="mb-3 space-y-2">
    <label>Chủ đề của sự kiện<textarea maxLength={250} placeholder="Ví dụ: tiệc cưới vintage trong vườn" value={concept} onChange={e => setConcept(e.target.value)} /></label>
    <div className="flex flex-wrap gap-2">{quickPrompts.map(prompt => <button type="button" key={prompt} disabled={conceptStatus === "loading"}
      onClick={() => setConcept(prompt)} className="rounded-full border px-3 py-1 text-xs">{prompt}</button>)}</div>
    {concept.trim().length < 3 && <small>Nhập ít nhất 3 ký tự hoặc chọn một chủ đề.</small>}
    <button type="button" disabled={concept.trim().length < 3 || conceptStatus === "loading"} onClick={() => void getRecommendations()}>
      {conceptStatus === "loading" ? "Đang phân tích…" : "Gợi ý cho tôi"}
    </button>
    {suggestion && <div className="space-y-2">
      {conceptStatus === "loading" && <p role="status">Đang phân tích chủ đề và tìm tài nguyên phù hợp…</p>}
      {conceptStatus === "error" && <p role="alert">AI Advisor hiện không khả dụng: {conceptError} Bạn vẫn có thể duyệt thư viện thủ công.</p>}
      {conceptStatus === "ready" && <><p role="status">{recommendations.length
        ? (conceptFallback ? "AI đang ở chế độ dự phòng — hiển thị gợi ý phù hợp phổ biến cho bạn." : "Gợi ý từ AI theo nội dung bạn nhập.")
        : "Chưa tìm thấy tài nguyên phù hợp. Hãy chọn thủ công trong thư viện."}</p>
        {conceptTags && <p className="text-xs text-plum/70">Chủ đề: {[...conceptTags.theme, ...conceptTags.mood, ...conceptTags.color].join(" · ") || "Chưa trích xuất được thẻ"}</p>}
        <div className="asset-grid">{recommendations.map(asset => <button type="button" key={asset.id} disabled={disabled && asset.type !== "frame"} onClick={() => onPick(asset)}>
          <img alt="" src={asset.preview_url || asset.file_url}/><strong>{asset.name}</strong><small>{asset.type === "frame" ? (asset.tags?.layout ? `Frame · ${asset.tags.layout.replace("x", "×")}` : "Frame") : "Sticker"}</small></button>)}</div>
      </>}
    </div>}<button type="button" onClick={onManual}>Quay lại chọn tay</button></section>}
    {!advisor && <><label className="asset-search"><Search size={14}/><input aria-label="Tìm trong thư viện" placeholder={type === "frame" ? "Tìm kiếm khung…" : "Tìm kiếm sticker…"} value={query} onChange={e => setQuery(e.target.value)}/></label>
    {type === "frame" && (
      <div className="theme-chips" aria-label="Lọc kích thước khung">
        {(["all", "1x1", "2x2", "1x4"] as const).map((opt) => (
          <button key={opt} type="button" aria-pressed={frameLayoutFilter === opt} onClick={() => setFrameLayoutFilter(opt)}>
            {opt === "all" ? "Tất cả khung" : opt.replace("x", "×")}
          </button>
        ))}
      </div>
    )}
    <div className="theme-chips">{["",...themes].map(tag => <button key={tag} aria-pressed={tag === theme} onClick={() => setTheme(tag)}>{tag || "Tất cả"}</button>)}</div>
    <div className="asset-grid">{visible.map(asset => <button key={asset.id} disabled={disabled} onClick={() => onPick(asset)}>
    <img src={asset.preview_url || asset.file_url} alt="" loading="lazy"/><strong>{asset.name}</strong><small>{type === "frame" ? (asset.tags?.layout ? `Frame · ${asset.tags.layout.replace("x", "×")}` : "Frame") : "Sticker"}</small>
  </button>)}</div>{!visible.length && status === "ready" && <p>Không tìm thấy tài nguyên.</p>}
    </>}
    {status === "loading" && <small role="status">Đang tải thư viện…</small>}
    {status === "error" && <small role="status">Không tải được thư viện sự kiện. <button onClick={() => setRetry(retry + 1)}>Thử lại</button></small>}</>;
}
