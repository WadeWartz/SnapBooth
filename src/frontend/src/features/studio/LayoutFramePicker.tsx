import { useEffect, useState } from "react";
import { Check, Loader2, X } from "lucide-react";
import { toast } from "sonner";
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
  onContinue: (selection: StudioSelection) => void;
  onClose: () => void;
}

export default function LayoutFramePicker({
  onContinue,
  onClose,
}: LayoutFramePickerProps) {
  const [layouts, setLayouts] = useState<LayoutOption[]>([]);
  const [frames, setFrames] = useState<FrameOption[]>([]);
  const [layoutId, setLayoutId] = useState<LayoutOption["id"] | null>(null);
  const [frameId, setFrameId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([fetchLayouts(), fetchFrames()])
      .then(([availableLayouts, availableFrames]) => {
        if (!active) return;
        setLayouts(availableLayouts);
        setFrames(availableFrames);
        setLayoutId(availableLayouts[0]?.id ?? null);
      })
      .catch((error: unknown) => {
        console.error("Could not load studio options:", error);
        toast.error("Không thể tải bố cục và khung ảnh. Vui lòng thử lại.");
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const selectedLayout = layouts.find((layout) => layout.id === layoutId);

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

        {isLoading ? (
          <div className="flex h-48 items-center justify-center gap-2 text-sm text-plum/60">
            <Loader2 className="size-4 animate-spin" /> Đang tải lựa chọn...
          </div>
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
                  aria-pressed={layout.id === layoutId}
                  onClick={() => setLayoutId(layout.id)}
                  className={`rounded-2xl border p-4 text-left transition ${
                    layout.id === layoutId ? "border-brand bg-blush" : "border-black/10 bg-white hover:border-brand/50"
                  }`}
                >
                  <span className="flex items-center justify-between font-extrabold">
                    {layout.name}
                    {layout.id === layoutId && <Check className="size-4 text-brand" />}
                  </span>
                  <span className="mt-1 block text-xs text-plum/65">{layout.description}</span>
                  <span className="mt-2 block text-[11px] font-bold text-brand">{layout.capture_count} ảnh</span>
                </button>
              ))}
            </div>

            <div className="mt-6 flex items-center justify-between">
              <h3 className="text-sm font-extrabold">Khung ảnh</h3>
              <button
                type="button"
                aria-pressed={frameId === null}
                onClick={() => setFrameId(null)}
                className={`rounded-full px-3 py-1.5 text-xs font-bold ${frameId === null ? "bg-brand text-white" : "bg-white"}`}
              >
                Không dùng khung
              </button>
            </div>
            {frames.length > 0 ? (
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {frames.map((frame) => (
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
                    <span className="block truncate px-3 pb-3 text-xs font-bold">{frame.name}</span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="mt-3 rounded-xl bg-white p-4 text-xs text-plum/60">Chưa có khung ảnh. Bạn vẫn có thể tiếp tục.</p>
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
