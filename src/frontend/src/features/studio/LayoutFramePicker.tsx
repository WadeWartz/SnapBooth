import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Loader2, X } from "lucide-react";
import {
  fetchFrames,
  fetchLayouts,
  type FrameOption,
  type LayoutOption,
} from "./api";

export interface StudioSelection {
  layout: LayoutOption;
  frame: FrameOption | null;
}

interface LayoutFramePickerProps {
  allowedLayouts: string[];
  onContinue: (selection: StudioSelection) => void;
  onClose: () => void;
}

type FrameLayoutFilter = "all" | "1x1" | "2x2" | "1x4";

function toFrameLayout(layoutId?: LayoutOption["id"]): "1x1" | "2x2" | "1x4" {
  if (layoutId === "2x2") return "2x2";
  if (layoutId === "1x4") return "1x4";
  return "1x1";
}

function getFrameLayout(frame: FrameOption): "1x1" | "2x2" | "1x4" | null {
  const raw = frame.layout ?? (typeof frame.tags?.layout === "string" ? frame.tags.layout : null);
  if (raw === "1x1" || raw === "2x2" || raw === "1x4") return raw;
  return null;
}

export default function LayoutFramePicker({
  allowedLayouts,
  onContinue,
  onClose,
}: LayoutFramePickerProps) {
  const [layoutId, setLayoutId] = useState<LayoutOption["id"] | null>(null);
  const [frameId, setFrameId] = useState<string | null>(null);
  const [frameFilter, setFrameFilter] = useState<FrameLayoutFilter | "auto">("auto");
  const layoutQuery = useQuery({ queryKey: ["studio-layouts"], queryFn: fetchLayouts });
  const frameQuery = useQuery({ queryKey: ["studio-frames"], queryFn: fetchFrames });
  const frames = frameQuery.data ?? [];
  const layouts = (layoutQuery.data ?? []).filter(({ id }) => allowedLayouts.includes(id));
  const selectedLayout = layouts.find((layout) => layout.id === layoutId) ?? layouts[0];
  const activeFrameFilter: FrameLayoutFilter =
    frameFilter === "auto" ? toFrameLayout(selectedLayout?.id) : frameFilter;
  const visibleFrames = frames.filter((frame) => {
    if (activeFrameFilter === "all") return true;
    const fl = getFrameLayout(frame);
    return !fl || fl === activeFrameFilter;
  });
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="studio-picker-title"
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-3xl bg-cream p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="studio-picker-title" className="text-xl font-extrabold">Chọn bố cục & khung ảnh</h2>
            <p className="mt-1 text-sm text-plum/65">Chọn cách sắp xếp ảnh và một khung trang trí (không bắt buộc).</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng lựa chọn" className="rounded-full p-2 hover:bg-blush">
            <X className="size-5" />
          </button>
        </div>

        {layoutQuery.isLoading || frameQuery.isLoading ? (
          <div className="flex h-48 items-center justify-center gap-2 text-sm text-plum/60">
            <Loader2 className="size-4 animate-spin" /> Đang tải lựa chọn...
          </div>
        ) : layoutQuery.isError || frameQuery.isError ? (
          <p role="alert" className="mt-8 text-red-700">Không tải được lựa chọn. <button className="font-bold underline" onClick={() => { void layoutQuery.refetch(); void frameQuery.refetch(); }}>Thử lại</button></p>
        ) : layouts.length === 0 ? (
          <p role="alert" className="mt-8 rounded-xl bg-red-50 p-4 text-sm text-red-700">
            Không có bố cục khả dụng. Vui lòng tải lại trang hoặc thử lại sau.
          </p>
        ) : (
          <>
            <h3 className="mt-6 text-sm font-extrabold">Bố cục</h3>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {layouts.map((layout) => (
                <button
                  type="button"
                  key={layout.id}
                  aria-pressed={layout.id === selectedLayout?.id}
                  onClick={() => {
                    setLayoutId(layout.id);
                    setFrameFilter("auto");
                    setFrameId(null);
                  }}
                  className={`rounded-2xl border p-4 text-left transition ${
                    layout.id === selectedLayout?.id ? "border-brand bg-blush" : "border-black/10 bg-white hover:border-brand/50"
                  }`}
                >
                  <span className="flex items-center justify-between font-extrabold">
                    {layout.name}
                    {layout.id === selectedLayout?.id && <Check className="size-4 text-brand" />}
                  </span>
                  <span className="mt-1 block text-xs text-plum/65">{layout.description}</span>
                  <span className="mt-2 block text-[11px] font-bold text-brand">{layout.capture_count} ảnh</span>
                </button>
              ))}
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-extrabold">Khung ảnh</h3>
              <div className="flex flex-wrap items-center gap-1.5">
                {(["all", "1x1", "2x2", "1x4"] as const).map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    aria-pressed={activeFrameFilter === opt}
                    onClick={() => setFrameFilter(opt)}
                    className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${
                      activeFrameFilter === opt ? "bg-plum text-white" : "bg-white text-plum"
                    }`}
                  >
                    {opt === "all" ? "Tất cả" : opt.replace("x", "×")}
                  </button>
                ))}
                <button
                  type="button"
                  aria-pressed={frameId === null}
                  onClick={() => setFrameId(null)}
                  className={`rounded-full px-3 py-1 text-xs font-bold ${frameId === null ? "bg-brand text-white" : "bg-white"}`}
                >
                  Không dùng khung
                </button>
              </div>
            </div>
            {visibleFrames.length > 0 ? (
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {visibleFrames.map((frame) => {
                  const fl = getFrameLayout(frame);
                  return (
                    <button
                      type="button"
                      key={frame.id}
                      aria-pressed={frame.id === frameId}
                      onClick={() => setFrameId(frame.id)}
                      className={`overflow-hidden rounded-2xl border bg-white text-left ${
                        frame.id === frameId ? "border-brand ring-2 ring-brand/20" : "border-black/10"
                      }`}
                    >
                      <img src={frame.preview_url} alt="" className="aspect-square w-full object-contain p-2" />
                      <div className="flex items-center justify-between gap-1 px-3 pb-3">
                        <span className="truncate text-xs font-bold">{frame.name}</span>
                        {fl && <span className="shrink-0 rounded-full bg-blush px-1.5 py-0.5 text-[10px] font-bold text-brand">{fl.replace("x", "×")}</span>}
                      </div>
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="mt-3 rounded-xl bg-white p-4 text-xs text-plum/60">Chưa có khung phù hợp với bộ lọc này. Bạn có thể chọn "Tất cả" hoặc tiếp tục không dùng khung.</p>
            )}

            <button
              type="button"
              disabled={!selectedLayout}
              onClick={() => {
                if (!selectedLayout) return;
                onContinue({
                  layout: selectedLayout,
                  frame: frames.find((frame) => frame.id === frameId) ?? null,
                });
              }}
              className="mt-7 h-12 w-full rounded-full bg-brand text-sm font-extrabold text-white hover:bg-brand-dark disabled:opacity-50"
            >
              Tiếp tục đến camera
            </button>
          </>
        )}
      </section>
    </div>
  );
}
