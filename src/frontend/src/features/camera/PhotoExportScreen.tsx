import { useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { Check, Copy, Download, Share2, X } from "lucide-react";
import { downloadImageBlob } from "@/lib/download";
import type { PhotoItem } from "./api";

type ExportFormat = "png" | "jpeg";

export default function PhotoExportScreen({ imageData, photo, code, onClose }: {
  imageData: string;
  photo: PhotoItem;
  code: string;
  onClose: () => void;
}) {
  const [format, setFormat] = useState<ExportFormat>("png");
  const [notice, setNotice] = useState("");
  const origin = import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin;
  const shareUrl = new URL(`/e/${encodeURIComponent(code)}/album`, origin);
  shareUrl.searchParams.set("photo", photo.id);
  const canShare = photo.status === "approved";

  function exportImage() {
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const context = canvas.getContext("2d");
      if (!context) {
        setNotice("Không thể tạo tệp ảnh trên thiết bị này.");
        return;
      }
      context.drawImage(image, 0, 0);
      try {
        canvas.toBlob((blob) => {
          if (!blob) {
            setNotice("Không thể xuất ảnh. Hãy thử lại.");
            return;
          }
          const filename = `SnapBooth-${code}-${photo.id}.${format === "jpeg" ? "jpg" : "png"}`;
          void downloadImageBlob(blob, filename).then((outcome) => {
            if (outcome === "opened") {
              setNotice("Trên iOS, hãy nhấn giữ vào ảnh vừa mở và chọn 'Lưu vào Ảnh'.");
            } else if (outcome !== "cancelled") {
              setNotice(`Đã tải ảnh ${format.toUpperCase()}.`);
            }
          });
        }, format === "jpeg" ? "image/jpeg" : "image/png", 0.94);
      } catch {
        setNotice("Trình duyệt không cho phép xuất ảnh này. Hãy mở ảnh gốc và tải xuống.");
      }
    };
    image.onerror = () => setNotice("Không thể đọc ảnh để xuất. Hãy thử lại.");
    if (!imageData.startsWith("data:")) image.crossOrigin = "anonymous";
    image.src = imageData;
  }

  async function share() {
    if (!canShare) return;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Ảnh SnapBooth", text: `Ảnh từ sự kiện ${code}`, url: shareUrl.href });
      } else {
        await navigator.clipboard.writeText(shareUrl.href);
        setNotice("Đã sao chép liên kết ảnh.");
      }
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") return;
      setNotice("Chưa chia sẻ được. Hãy sao chép liên kết bên dưới.");
    }
  }

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(shareUrl.href);
      setNotice("Đã sao chép liên kết ảnh.");
    } catch {
      setNotice("Trình duyệt không cho phép sao chép. Hãy chọn liên kết để sao chép thủ công.");
    }
  }

  return (
    <main className="fixed inset-0 z-[60] overflow-y-auto bg-cream px-4 py-6 text-plum sm:px-8 sm:py-10">
      <div className="mx-auto max-w-5xl">
        <header className="relative flex items-center justify-center gap-4 text-center">
          <div>
            <p className="text-xs font-extrabold uppercase tracking-widest text-brand">Ảnh đã hoàn tất</p>
            <h1 className="mx-10 mt-1 text-2xl font-extrabold sm:text-3xl">Xuất & chia sẻ ảnh</h1>
          </div>
          <button type="button" aria-label="Đóng màn hình xuất ảnh" onClick={onClose}
            className="absolute right-0 grid size-9 place-items-center rounded-full bg-white shadow-sm"><X /></button>
        </header>

        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.3fr)_minmax(18rem,0.7fr)]">
          <section className="rounded-3xl bg-white p-4 shadow-sm sm:p-6">
            <img src={imageData} alt="Ảnh photobooth đã chỉnh sửa"
              className="mx-auto max-h-[68dvh] w-full rounded-2xl bg-plum/5 object-contain" />
            <p className="mt-3 text-center text-sm text-plum/65">
              {photo.status === "pending" ? "Ảnh đang chờ Host duyệt."
                : photo.status === "approved" ? "Ảnh đã được duyệt và có trong album công khai."
                : "Ảnh hiện không hiển thị công khai trong album."}
            </p>
          </section>

          <aside className="space-y-5">
            <section className="rounded-3xl bg-white p-6 shadow-sm">
              <h2 className="text-lg font-extrabold">Tải về thiết bị</h2>
              <label className="mt-4 block text-sm font-bold" htmlFor="export-format">Định dạng ảnh</label>
              <select id="export-format" value={format} onChange={(event) => setFormat(event.target.value as ExportFormat)}
                className="mt-2 h-11 w-full rounded-xl border border-black/10 px-3">
                <option value="png">PNG · chất lượng cao</option>
                <option value="jpeg">JPEG · dung lượng nhỏ hơn</option>
              </select>
              <button type="button" onClick={exportImage}
                className="mt-4 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-full bg-brand px-5 font-bold text-white">
                <Download size={17} /> Tải ảnh {format.toUpperCase()}
              </button>
            </section>

            <section className="rounded-3xl bg-white p-6 shadow-sm">
              <h2 className="text-lg font-extrabold">Chia sẻ ảnh</h2>
              {canShare ? <>
                <QRCodeSVG value={shareUrl.href} size={176} marginSize={4}
                  title={`Mã QR mở ảnh trong sự kiện ${code}`} className="mx-auto my-4 rounded-lg bg-white" />
                <label htmlFor="photo-share-url" className="text-xs font-bold">Liên kết ảnh</label>
                <input id="photo-share-url" readOnly value={shareUrl.href}
                  onFocus={(event) => event.currentTarget.select()}
                  className="mt-1 h-11 w-full rounded-xl border border-black/10 px-3 text-sm" />
                <div className="mt-3 flex gap-2">
                  <button type="button" onClick={() => void copyLink()}
                    className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-full border border-brand/30 px-3 text-sm font-bold text-brand">
                    <Copy size={16} /> Sao chép link
                  </button>
                  <button type="button" onClick={() => void share()}
                    className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-full bg-plum px-3 text-sm font-bold text-white">
                    <Share2 size={16} /> Chia sẻ
                  </button>
                </div>
              </> : <p role="status" className="mt-3 rounded-xl bg-blush p-3 text-sm">
                {photo.status === "pending" ? "Ảnh sẽ có liên kết chia sẻ sau khi được Host duyệt."
                  : "Ảnh không được duyệt nên chưa thể chia sẻ công khai."}
              </p>}
            </section>
          </aside>
        </div>

        {notice && <p role="status" className="mx-auto mt-4 flex max-w-xl items-center justify-center gap-2 text-sm font-bold">
          <Check size={16} /> {notice}
        </p>}
        <button type="button" onClick={onClose}
          className="mx-auto mt-6 block min-h-11 rounded-full border border-brand/30 px-6 text-sm font-bold text-brand">
          Quay về sự kiện
        </button>
      </div>
    </main>
  );
}
