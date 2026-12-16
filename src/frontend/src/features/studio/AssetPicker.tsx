import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { guestApi } from "@/features/join/api";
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

function isAiEligible(asset: Asset): boolean {
  const themes = (asset.tags?.theme ?? []).map((t) => t.trim().toLowerCase()).filter(Boolean);
  return themes.length > 0 && !themes.includes("others");
}

function scoreAssetAgainstTags(
  asset: Asset,
  tags: { theme: string[]; mood: string[]; color: string[] },
  preferredLayout?: "1x1" | "2x2" | "1x4",
): number {
  const targetThemes = new Set(tags.theme.map((t) => t.trim().toLowerCase()));
  const targetMoods = new Set(tags.mood.map((m) => m.trim().toLowerCase()));
  const targetColors = new Set(tags.color.map((c) => c.trim().toLowerCase()));
  const aThemes = new Set((asset.tags?.theme ?? []).map((t) => t.trim().toLowerCase()));
  const aMoods = new Set((asset.tags?.mood ?? []).map((m) => m.trim().toLowerCase()));
  const aColors = new Set((asset.tags?.color ?? []).map((c) => c.trim().toLowerCase()));
  let score = 0;
  for (const t of targetThemes) if (aThemes.has(t)) score += 3;
  for (const m of targetMoods) if (aMoods.has(m)) score += 2;
  for (const c of targetColors) if (aColors.has(c)) score += 1;
  if (score > 0 && asset.type === "frame" && preferredLayout && asset.tags?.layout === preferredLayout) {
    score += 1;
  }
  return score;
}

export default function AssetPicker({ type, disabled, onPick, advisor, onManual, preferredLayout, eventCode }: {
  advisor: boolean; onManual: () => void; type: "frame" | "sticker"; disabled: boolean; onPick: (asset: Asset) => void; preferredLayout?: "1x1" | "2x2" | "1x4"; eventCode?: string;
}) {
  const [query, setQuery] = useState("");
  const [frameLayoutFilter, setFrameLayoutFilter] = useState<"all" | "1x1" | "2x2" | "1x4">(
    type === "frame" && preferredLayout ? preferredLayout : "all",
  );
  const [aiTypeFilter, setAiTypeFilter] = useState<"all" | "frame" | "sticker">("all");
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
      let authToken: string | null = null;
      if (eventCode) {
        const normalized = eventCode.trim().toUpperCase();
        const matched = Object.values(useGuestStore.getState().sessions).find(
          (s) => s.expiresAt > Date.now() && s.eventCode?.toUpperCase() === normalized,
        );
        authToken = matched?.token ?? null;
      }
      if (!authToken) {
        authToken = useAuthStore.getState().token ?? null;
      }
      const base = String(api.defaults.baseURL).replace(/\/$/, "");
      const assetsPath = base.endsWith("/v1") ? "/assets" : "/v1/assets";

      const [{ data }, allCatalog] = await Promise.all([
        guestApi.post(
          "/ai/recommend",
          {
            prompt,
            asset_types: ["sticker", "frame"],
            limit: 30,
          },
          authToken ? { headers: { Authorization: `Bearer ${authToken}` } } : undefined,
        ),
        (async () => {
          const collected: Asset[] = [];
          try {
            for (const assetType of ["frame", "sticker"] as const) {
              for (let page = 1; ; page++) {
                const res = await api.get(assetsPath, { params: { type: assetType, page, limit: 200 } });
                const pageItems = (res.data?.data?.items ?? []).map(resolveSeedAsset);
                collected.push(...pageItems);
                if (!pageItems.length || pageItems.length < 200) break;
              }
            }
          } catch {
            // Fall back to server AI items alone if catalog fetch fails
          }
          return collected;
        })(),
      ]);

      const result = data.data as {
        items: Asset[];
        extracted_tags?: { theme?: string[]; mood?: string[]; color?: string[] };
        fallback_used?: boolean;
      };
      const extracted = {
        theme: result.extracted_tags?.theme ?? [],
        mood: result.extracted_tags?.mood ?? [],
        color: result.extracted_tags?.color ?? [],
      };
      const serverItems = (result.items ?? []).map(resolveSeedAsset);

      // Combine full catalog with server AI items and rank deterministically against extracted AI tags
      // so every Host/Admin frame & sticker visible in the manual library is equally discoverable by AI.
      const byId = new Map<string, Asset>();
      for (const asset of allCatalog) byId.set(asset.id, asset);
      for (const asset of serverItems) byId.set(asset.id, asset);

      const hasExtractedTags =
        extracted.theme.length > 0 || extracted.mood.length > 0 || extracted.color.length > 0;
      const scored = hasExtractedTags
        ? Array.from(byId.values())
            .filter(isAiEligible)
            .map((asset) => ({ asset, score: scoreAssetAgainstTags(asset, extracted, preferredLayout) }))
            .filter((entry) => entry.score > 0)
            .sort((a, b) => b.score - a.score)
            .map((entry) => entry.asset)
        : [];

      const finalItems = scored.length > 0 ? scored.slice(0, 30) : serverItems;
      setRecommendations(finalItems);
      setConceptTags(extracted);
      setConceptFallback(scored.length === 0 && Boolean(result.fallback_used));
      setAiTypeFilter("all");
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
    <button type="button" className="primary mr-2" disabled={concept.trim().length < 3 || conceptStatus === "loading"} onClick={() => void getRecommendations()}>
      {conceptStatus === "loading" ? "Đang phân tích…" : "Gợi ý cho tôi"}
    </button>
    {suggestion && <div className="space-y-2">
      {conceptStatus === "loading" && <p role="status">Đang phân tích chủ đề và tìm tài nguyên phù hợp…</p>}
      {conceptStatus === "error" && <p role="alert">AI Advisor hiện không khả dụng: {conceptError} Bạn vẫn có thể duyệt thư viện thủ công.</p>}
      {conceptStatus === "ready" && <><p role="status">{recommendations.length
        ? (conceptFallback ? "AI đang ở chế độ dự phòng — hiển thị gợi ý phù hợp phổ biến cho bạn." : "Gợi ý từ AI theo nội dung bạn nhập.")
        : "Chưa tìm thấy tài nguyên phù hợp. Hãy chọn thủ công trong thư viện."}</p>
        {conceptTags && <p className="text-xs text-plum/70">Chủ đề: {[...conceptTags.theme, ...conceptTags.mood, ...conceptTags.color].join(" · ") || "Chưa trích xuất được thẻ"}</p>}
        {recommendations.length > 0 && (
          <div className="theme-chips" aria-label="Lọc kết quả gợi ý AI">
            {(["all", "frame", "sticker"] as const).map((opt) => (
              <button key={opt} type="button" aria-pressed={aiTypeFilter === opt} onClick={() => setAiTypeFilter(opt)}>
                {opt === "all" ? `Tất cả (${recommendations.length})` : opt === "frame" ? "Khung" : "Sticker"}
              </button>
            ))}
          </div>
        )}
        <div className="asset-grid">{recommendations
          .filter((asset) => aiTypeFilter === "all" || asset.type === aiTypeFilter)
          .map(asset => <button type="button" key={asset.id} disabled={disabled && asset.type !== "frame"} onClick={() => onPick(asset)}>
          <img alt="" src={asset.preview_url || asset.file_url}/><strong>{asset.name}</strong><small>{asset.type === "frame" ? (asset.tags?.layout ? `Frame · ${asset.tags.layout.replace("x", "×")}` : "Frame") : "Sticker"}</small></button>)}</div>
      </>}
    </div>}<button type="button" className="primary" onClick={onManual}>Quay lại chọn tay</button></section>}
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
