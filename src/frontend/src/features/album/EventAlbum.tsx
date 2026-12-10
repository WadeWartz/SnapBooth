import { useEffect, useRef, useState } from "react";
import { Download, X } from "lucide-react";
import Masonry from "react-masonry-css";
import { saveAs } from "file-saver";
import type { PhotoItem } from "@/features/camera/api";

import PhotoActions from "./PhotoActions";

export default function EventAlbum({ photos, code, canDelete = () => false, reportToken }: {
  photos: PhotoItem[]; code: string; canDelete?: (photo: PhotoItem) => boolean; reportToken?: string;
}) {
  const [limit, setLimit] = useState(12);
  const [selectedId, setSelected] = useState<string | null>(() => new URLSearchParams(location.search).get("photo"));
  const selected = photos.find(photo => photo.id === selectedId);
  const unique = Array.from(new Map(photos.map(photo => [photo.id, photo])).values());
  const share = new URL(`/e/${encodeURIComponent(code)}/album`, import.meta.env.VITE_PUBLIC_APP_URL || location.origin);
  if (selected) share.searchParams.set("photo", selected.id);
  const trigger = useRef<HTMLButtonElement | null>(null);

  function close() {
    setSelected(null);
    trigger.current?.focus({ preventScroll: true });
  }

  return <>
    <Masonry breakpointCols={{ default: 3, 639: 2 }} className="flex gap-3" columnClassName="min-w-0 space-y-3">
      {unique.slice(0, limit).map((photo) => (
        <button key={photo.id} type="button" aria-label={`Mở ảnh của ${photo.uploader_name}`}
          onClick={(event) => { trigger.current = event.currentTarget; setSelected(photo.id); }}
          className="group relative block w-full overflow-hidden rounded-lg border-4 border-white bg-white text-left text-plum shadow-md focus-visible:outline-2">
          <img src={photo.thumbnail_url || photo.image_url} alt="" loading="lazy"
            onError={(event) => {
              if (event.currentTarget.getAttribute("src") !== photo.image_url) event.currentTarget.src = photo.image_url;
            }}
            className="min-h-20 w-full object-cover transition-transform group-hover:scale-105" />
          <span className="block bg-white px-1 py-2">
            <span className="block truncate text-xs font-bold">{photo.uploader_name}</span>
            <time dateTime={photo.created_at} className="block text-[10px] text-plum/65">
              {new Date(photo.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
            </time>
          </span>
        </button>
      ))}
    </Masonry>
    {limit < unique.length && <button className="mt-4 rounded-full border px-4 py-2" onClick={() => setLimit(n => n + 12)}>Tải thêm ảnh ({unique.length - limit})</button>}
    {selectedId && !selected && <p role="status">Ảnh đã được gỡ hoặc chưa công khai.</p>}
    {selected &&     <PhotoViewer key={selected.id} photo={selected} code={code} canDelete={canDelete(selected)} shareUrl={share.href}
      reportToken={reportToken} onClose={close} />}
  </>;
}

function PhotoViewer({ photo, code, onClose, shareUrl, canDelete, reportToken }: {
  photo: PhotoItem; code: string; onClose: () => void; shareUrl: string; canDelete: boolean; reportToken?: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const request = useRef<AbortController | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadFailed, setDownloadFailed] = useState(false);
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => {
    const element = dialog.current!;
    const previousOverflow = document.body.style.overflow;
    element.showModal();
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousOverflow;
      element.close();
      request.current?.abort();
    };
  }, []);

  async function download() {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setDownloading(true);
    setDownloadFailed(false);
    try {
      const response = await fetch(photo.image_url, { signal: controller.signal });
      if (!response.ok) throw new Error();
      const blob = await response.blob();
      const extensions: Record<string, string> = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/avif": "avif", "image/gif": "gif" };
      const extension = extensions[blob.type];
      saveAs(blob, `SnapBooth-${photo.id}${extension ? "." + extension : ""}`);
    } catch {
      if (!controller.signal.aborted) setDownloadFailed(true);
    } finally {
      request.current = null;
      if (!controller.signal.aborted) setDownloading(false);
    }
  }

  function dismiss() {
    dialog.current?.close();
    onClose();
  }

  return (
    <dialog ref={dialog} aria-labelledby="album-photo-title" onCancel={(event) => { event.preventDefault(); dismiss(); }}
      className="fixed inset-0 m-auto max-h-[92dvh] w-[min(92vw,48rem)] overflow-y-auto rounded-xl bg-white p-5 text-plum shadow-xl backdrop:bg-black/80">
      <header className="mb-3 flex items-center justify-between gap-3">
        <h2 id="album-photo-title" className="break-words font-bold">Ảnh của {photo.uploader_name}</h2>
        <button type="button" autoFocus onClick={dismiss} aria-label="Đóng ảnh" className="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/20"><X /></button>
      </header>
      <div className="grid items-center gap-5 sm:grid-cols-2"><div>
      {imageFailed ? <p role="alert" className="py-8 text-center">Chưa hiển thị được ảnh gốc.</p> :
        <img src={photo.image_url} alt={`Ảnh của ${photo.uploader_name}`} onError={() => setImageFailed(true)}
          className="max-h-[62dvh] w-full rounded-xl bg-lilac/60 object-contain" />}
      </div><div><p className="text-sm font-bold">{photo.uploader_name}</p><time className="text-xs text-plum/65">{new Date(photo.created_at).toLocaleString("vi-VN")}</time>
      <button type="button" disabled={downloading} onClick={download}
        className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-lg bg-brand px-5 text-sm font-bold text-white disabled:opacity-60">
        <Download size={16} />{downloading ? "Đang tải…" : downloadFailed ? "Thử tải lại" : "Tải ảnh"}
      </button>
      {downloadFailed && <p role="alert" className="mt-3 text-sm">Chưa tải được ảnh. <a className="underline" href={photo.image_url} target="_blank" rel="noreferrer">Mở ảnh gốc ở tab mới</a></p>}
      <PhotoActions shareUrl={shareUrl} canDelete={canDelete} photoId={photo.id} eventCode={code}
        reportToken={reportToken} onDeleted={dismiss} />
      </div></div>
    </dialog>
  );
}
