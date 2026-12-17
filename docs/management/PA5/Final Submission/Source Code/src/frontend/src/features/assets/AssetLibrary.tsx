import { useEffect, useState } from "react";
import { useAuthStore } from "@/stores/authStore";
import { Button } from "@/components/ui/button";
import { Workspace, ConfirmAction, card, input } from "@/components/ui/workspace";
import { getErrorMessage } from "@/features/auth/api";
import {
  DEFAULT_TAXONOMY,
  deleteAsset,
  fetchTagTaxonomy,
  listAssets,
  uploadAsset,
  type AssetKind,
  type AssetTaxonomy,
  type FrameLayoutType,
  type GraphicAsset,
} from "./api";

const FRAME_LAYOUTS: { id: FrameLayoutType; label: string; hint: string }[] = [
  { id: "1x1", label: "1×1", hint: "Ảnh đơn / Polaroid" },
  { id: "2x2", label: "2×2", hint: "Lưới 4 ảnh (2×2)" },
  { id: "1x4", label: "1×4", hint: "Dải dọc 4 ảnh (1×4)" },
];

const THEME_LABELS: Record<string, string> = {
  wedding: "Wedding · Đám cưới",
  graduation: "Graduation · Kỷ yếu",
  birthday: "Birthday · Sinh nhật",
  party: "Party · Tiệc tùng",
  retro: "Retro · Hoài cổ",
  tet: "Tết · Lễ hội",
  corporate: "Corporate · Công ty",
  romantic: "Romantic · Lãng mạn",
  travel: "Travel · Du lịch",
  Others: "Others · Khác",
};

function assetTags(asset: GraphicAsset) {
  return [...asset.tags.theme, ...asset.tags.mood, ...asset.tags.color];
}

export function AssetLibraryContent({ mode = "host" }: { mode?: "host" | "admin" }) {
  const user = useAuthStore(s => s.user)!;
  const isAdminMode = mode === "admin" && user.role === "admin";
  const [items, setItems] = useState<GraphicAsset[]>([]);
  const [uploading, setUploading] = useState(false);
  const [typeFilter, setTypeFilter] = useState<AssetKind | "all">("all");
  const [frameLayoutFilter, setFrameLayoutFilter] = useState<FrameLayoutType | "all">("all");
  const [success, setSuccess] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const [kind, setKind] = useState<AssetKind>("sticker");
  const [frameLayout, setFrameLayout] = useState<FrameLayoutType>("1x1");
  const [name, setName] = useState("");
  const [taxonomy, setTaxonomy] = useState<AssetTaxonomy>(DEFAULT_TAXONOMY);
  const [selectedThemes, setSelectedThemes] = useState<string[]>(["Others"]);
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [selectedColors, setSelectedColors] = useState<string[]>([]);
  const [file, setFile] = useState<File>();
  const [error, setError] = useState("");
  const [loadError, setLoadError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [filter, setFilter] = useState("");
  const [detail, setDetail] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setLoadError("");
    listAssets(controller.signal).then(setItems).catch(loadFailure => {
      if (!controller.signal.aborted) setLoadError(getErrorMessage(loadFailure));
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    const controller = new AbortController();
    void fetchTagTaxonomy(controller.signal).then((result) => {
      if (!controller.signal.aborted) setTaxonomy(result);
    });
    return () => controller.abort();
  }, []);

  function toggleTheme(theme: string) {
    if (theme === "Others") {
      setSelectedThemes(["Others"]);
      setSelectedMoods([]);
      setSelectedColors([]);
      return;
    }
    setSelectedThemes((current) => {
      const withoutOthers = current.filter((item) => item !== "Others");
      const next = withoutOthers.includes(theme)
        ? withoutOthers.filter((item) => item !== theme)
        : [...withoutOthers, theme];
      return next.length ? next : ["Others"];
    });
  }

  function toggleTag(value: string, setter: React.Dispatch<React.SetStateAction<string[]>>) {
    setter((current) => (current.includes(value) ? current.filter((item) => item !== value) : [...current, value]));
  }

  useEffect(() => {
    if (!file) { setPreviewUrl(""); return; }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function select(f?: File) {
    setError("");
    if (f && !["image/png","image/jpeg","image/webp"].includes(f.type)) { setFile(undefined); setError("Chọn ảnh PNG, JPEG hoặc WebP."); return; }
    if (f && f.size > 5 * 1024 * 1024) { setFile(undefined); setError("Tệp ảnh không được vượt quá 5 MB."); return; }
    setFile(f);
    if (f && !name.trim()) setName(f.name.replace(/\.[^.]+$/, ""));
  }
  async function remove(asset: GraphicAsset) {
    setError("");
    try {
      await deleteAsset(asset.id);
      setItems(current => current.filter(item => item.id !== asset.id));
      setDetail("");
    } catch (deleteError) {
      setError(getErrorMessage(deleteError));
    }
  }
  const visible = items.filter((a) => {
    if (typeFilter !== "all" && a.type !== typeFilter) return false;
    if (typeFilter === "frame" && frameLayoutFilter !== "all" && a.tags.layout !== frameLayoutFilter) return false;
    return [a.name, a.type, a.tags.layout ?? "", ...assetTags(a)]
      .join(" ")
      .toLowerCase()
      .includes(filter.trim().toLowerCase());
  });
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3"><Button variant={uploading ? "outline" : "default"} disabled={saving} onClick={() => {setUploading(!uploading); setSuccess(""); setError("");}}>
      {uploading ? "Về thư viện" : "Tải tài nguyên lên"}</Button>{success && <p role="status" className="font-bold text-emerald-700">{success}</p>}</div>
    {uploading && <form className={card + " grid items-start gap-5 md:grid-cols-2"} onSubmit={async e => {
      e.preventDefault();
      const form = e.currentTarget;
      if (!file || !name.trim()) { setError("Chọn tệp ảnh và nhập tên."); return; }
      setSaving(true);
      setError("");
      try {
        await uploadAsset(
          file,
          name.trim(),
          kind,
          selectedThemes,
          selectedMoods,
          selectedColors,
          kind === "frame" ? frameLayout : undefined,
          isAdminMode,
        );
        setSuccess("Tải lên thành công · " + name.trim()); setUploading(false); setTypeFilter("all");
        form.reset();
        setFile(undefined); setName(""); setFrameLayout("1x1"); setSelectedThemes(["Others"]); setSelectedMoods([]); setSelectedColors([]); setFilter("");
        setRetry(value => value + 1);
      } catch (uploadError) {
        setError(getErrorMessage(uploadError));
      } finally {
        setSaving(false);
      }
    }}><div className="space-y-3"><h2 className="text-xl font-bold">Tệp tài nguyên</h2>
      <label className="grid min-h-44 cursor-pointer place-content-center gap-2 rounded-xl border border-dashed border-brand/40 bg-blush/50 p-4 text-center" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); select(e.dataTransfer.files[0]); }}>
        Kéo ảnh vào đây hoặc chọn tệp<input type="file" className="block" accept="image/png,image/jpeg,image/webp" onChange={e => select(e.target.files?.[0])} />{previewUrl && <img src={previewUrl} alt="Xem trước tài nguyên" className="mx-auto max-h-36 object-contain" />}{file?.name}</label>
      </div><div className="min-w-0 space-y-3"><h2 className="text-xl font-bold">Thông tin tài nguyên</h2><label className="block">Tên tài nguyên<input required className={input} value={name} onChange={e => setName(e.target.value)} /></label>
      <label className="block">Loại<select className={input} value={kind} onChange={e => setKind(e.target.value === "frame" ? "frame" : "sticker")}><option value="sticker">Sticker</option><option value="frame">Khung</option></select></label>
      {kind === "frame" && (
        <fieldset className="space-y-2 rounded-xl border border-brand/20 bg-blush/35 p-3">
          <legend className="text-sm font-bold">Bố cục khung ảnh (tránh tràn / kéo giãn)</legend>
          <p className="text-xs text-plum/70">Chọn đúng tỷ lệ khung bạn đang tải lên để hệ thống lọc khớp khi chụp ảnh.</p>
          <div className="grid grid-cols-3 gap-2">
            {FRAME_LAYOUTS.map((item) => {
              const active = frameLayout === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setFrameLayout(item.id)}
                  className={`rounded-xl border px-3 py-2 text-left text-xs transition ${
                    active ? "border-brand bg-brand text-white" : "border-plum/15 bg-white text-plum hover:border-brand/50"
                  }`}
                >
                  <strong className="block text-sm">{item.label}</strong>
                  <span className={active ? "text-white/85" : "text-plum/60"}>{item.hint}</span>
                </button>
              );
            })}
          </div>
        </fieldset>
      )}
      <fieldset className="space-y-2">
        <legend className="text-sm font-bold">Chủ đề (đồng bộ cho AI gợi ý)</legend>
        <p className="text-xs text-plum/65">Chọn một hoặc nhiều chủ đề có sẵn. Nếu không thuộc chủ đề nào, chọn <strong>Others</strong> (AI sẽ không tự gợi ý).</p>
        <div className="flex flex-wrap gap-2">
          {taxonomy.themes.map((theme) => {
            const active = selectedThemes.includes(theme);
            return (
              <button
                key={theme}
                type="button"
                aria-pressed={active}
                onClick={() => toggleTheme(theme)}
                className={`rounded-full border px-3 py-1.5 text-xs font-bold transition ${
                  active ? "border-brand bg-brand text-white" : "border-plum/15 bg-white text-plum hover:border-brand/50"
                }`}
              >
                {THEME_LABELS[theme] ?? theme}
              </button>
            );
          })}
          <button
            type="button"
            aria-pressed={selectedThemes.includes("Others")}
            onClick={() => toggleTheme("Others")}
            className={`rounded-full border px-3 py-1.5 text-xs font-bold transition ${
              selectedThemes.includes("Others")
                ? "border-plum bg-plum text-white"
                : "border-plum/20 bg-blush/50 text-plum hover:border-plum/50"
            }`}
          >
            {THEME_LABELS.Others}
          </button>
        </div>
      </fieldset>
      {!selectedThemes.includes("Others") && (
        <details className="rounded-xl border border-plum/10 bg-blush/30 p-3 text-xs">
          <summary className="cursor-pointer font-bold text-plum">Tùy chọn nâng cao cho AI: Phong cách (Mood) &amp; Tông màu (Color)</summary>
          <div className="mt-3 space-y-3">
            <div>
              <p className="mb-1.5 font-bold text-plum/80">Phong cách (Mood)</p>
              <div className="flex flex-wrap gap-1.5">
                {taxonomy.moods.map((mood) => {
                  const active = selectedMoods.includes(mood);
                  return (
                    <button
                      key={mood}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleTag(mood, setSelectedMoods)}
                      className={`rounded-full border px-2.5 py-1 text-[11px] font-bold ${
                        active ? "border-brand bg-brand text-white" : "border-plum/15 bg-white text-plum"
                      }`}
                    >
                      {mood}
                    </button>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="mb-1.5 font-bold text-plum/80">Tông màu (Color)</p>
              <div className="flex flex-wrap gap-1.5">
                {taxonomy.colors.map((color) => {
                  const active = selectedColors.includes(color);
                  return (
                    <button
                      key={color}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleTag(color, setSelectedColors)}
                      className={`rounded-full border px-2.5 py-1 text-[11px] font-bold ${
                        active ? "border-brand bg-brand text-white" : "border-plum/15 bg-white text-plum"
                      }`}
                    >
                      {color}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </details>
      )}
      {error && <p role="alert">{error}</p>}<Button disabled={saving}>{saving ? "Đang tải lên…" : "Thêm tài nguyên"}</Button>
    </div></form>}{!uploading && <section className={card}><div className="flex flex-wrap gap-2">{(["all","frame","sticker"] as const).map(type => <Button key={type} variant={typeFilter === type ? "default" : "outline"} aria-pressed={typeFilter === type} onClick={() => { setTypeFilter(type); if (type !== "frame") setFrameLayoutFilter("all"); }}>{type === "all" ? "Tất cả" : type === "frame" ? "Khung" : "Sticker"}</Button>)}</div>
    {typeFilter === "frame" && (
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="font-bold text-plum/70">Lọc kích thước khung:</span>
        {(["all", "1x1", "2x2", "1x4"] as const).map((layoutOpt) => (
          <button
            key={layoutOpt}
            type="button"
            aria-pressed={frameLayoutFilter === layoutOpt}
            onClick={() => setFrameLayoutFilter(layoutOpt)}
            className={`rounded-full border px-3 py-1 font-bold ${
              frameLayoutFilter === layoutOpt ? "border-brand bg-brand text-white" : "border-plum/15 bg-white text-plum"
            }`}
          >
            {layoutOpt === "all" ? "Tất cả khung" : layoutOpt.replace("x", "×")}
          </button>
        ))}
      </div>
    )}
    {error && <p role="alert">{error}</p>}<input aria-label="Tìm tài nguyên" className={input} placeholder="Tìm tên hoặc chủ đề" value={filter} onChange={e => setFilter(e.target.value)} />
    {loading && <p role="status">Đang tải tài nguyên từ máy chủ…</p>}
    {loadError && <p role="alert">{loadError} <button type="button" onClick={() => setRetry(value => value + 1)}>Thử lại</button></p>}
    <div className="grid gap-4 sm:grid-cols-3">{visible.map(a => {
      const canDelete = isAdminMode || user.id === a.created_by;
      const ownerLabel = a.is_system ? "Hệ thống" : user.id === a.created_by ? "Của bạn" : "Host tải lên";
      return <article key={a.id} className="space-y-2">
        <button type="button" aria-expanded={detail === a.id} className="w-full text-left" onClick={() => setDetail(detail === a.id ? "" : a.id)}><img className="h-36 w-full rounded-xl bg-blush object-contain" alt="" src={a.preview_url || a.file_url}/><div className="mt-1 flex items-center justify-between gap-2"><strong className="truncate">{a.name}</strong><div className="flex shrink-0 items-center gap-1">{a.type === "frame" && a.tags.layout && <span className="rounded-full bg-plum/10 px-2 py-0.5 text-[10px] font-bold text-plum">{a.tags.layout.replace("x", "×")}</span>}<span className="rounded-full bg-blush px-2 py-0.5 text-[10px] font-bold text-brand">{ownerLabel}</span></div></div></button>
        {detail === a.id && <><p className="text-sm">{a.type === "frame" ? `Khung${a.tags.layout ? ` (${a.tags.layout.replace("x", "×")})` : ""}` : "Sticker"} · {assetTags(a).join(", ") || "Chưa gắn chủ đề"}</p>
        {canDelete
          ? <ConfirmAction label="Gỡ tài nguyên" description={`Gỡ "${a.name}" khỏi thư viện?`} onConfirm={() => { void remove(a); }} />
          : <p className="text-xs text-plum/60">Chỉ người tải lên hoặc Admin mới có quyền gỡ tài nguyên này.</p>}</>}</article>;
    })}</div>
    {!loading && !loadError && !visible.length && <p>Không tìm thấy tài nguyên.</p>}</section>}</div>;
}

export default function AssetLibrary() {
  return <Workspace title="Kho sticker và khung"><AssetLibraryContent mode="host" /></Workspace>;
}
