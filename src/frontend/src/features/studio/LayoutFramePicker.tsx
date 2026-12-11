import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Loader2, X } from "lucide-react";
import {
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

export default function LayoutFramePicker({
  allowedLayouts,
  onContinue,
  onClose,
}: LayoutFramePickerProps) {
  const [layoutId, setLayoutId] = useState<LayoutOption["id"] | null>(null);
  const layoutQuery = useQuery({ queryKey: ["studio-layouts"], queryFn: fetchLayouts });
  const layouts = (layoutQuery.data ?? []).filter(({ id }) => allowedLayouts.includes(id));
  const selectedLayout = layouts.find((layout) => layout.id === layoutId) ?? layouts[0];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="studio-picker-title"
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-3xl bg-cream p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="studio-picker-title" className="text-xl font-extrabold">Chọn bố cục ảnh</h2>
            <p className="mt-1 text-sm text-plum/65">Chọn cách sắp xếp ảnh cho phiên của bạn.</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng lựa chọn" className="rounded-full p-2 hover:bg-blush">
            <X className="size-5" />
          </button>
        </div>

        {layoutQuery.isLoading ? (
          <div className="flex h-48 items-center justify-center gap-2 text-sm text-plum/60">
            <Loader2 className="size-4 animate-spin" /> Đang tải lựa chọn...
          </div>
        ) : layoutQuery.isError ? (
          <p role="alert" className="mt-8 text-red-700">Không tải được lựa chọn. <button className="font-bold underline" onClick={() => { void layoutQuery.refetch(); }}>Thử lại</button></p>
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
                  onClick={() => setLayoutId(layout.id)}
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

            <button
              type="button"
              disabled={!selectedLayout}
              onClick={() => {
                if (!selectedLayout) return;
                onContinue({
                  layout: selectedLayout,
                  frame: null,
                });
              }}
              className="mt-7 h-12 w-full rounded-full bg-brand text-sm font-extrabold text-white hover:bg-brand-dark disabled:opacity-50"
            >
              Tiếp tục
            </button>
          </>
        )}
      </section>
    </div>
  );
}
