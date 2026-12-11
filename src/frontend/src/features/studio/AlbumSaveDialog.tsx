import { useEffect, useRef, useState } from "react";
import { downloadImageDataUrl } from "@/lib/download";
import type { LayoutId } from "./api";

export interface AlbumSubmission {
  imageData: string;
  layout: LayoutId;
  eventCode: string;
  uploaderName: string;
}

export type SaveToAlbum = (photo: AlbumSubmission) => Promise<"approved" | "pending">;

interface Props {
  photo: AlbumSubmission;
  onSave?: SaveToAlbum;
  onClose: () => void;
}

export default function AlbumSaveDialog({ photo, onSave, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [status, setStatus] = useState<"ready" | "saving" | "approved" | "pending" | "error">("ready");
  const [downloadNote, setDownloadNote] = useState("");
  const completed = status === "approved" || status === "pending";
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);

  async function submit() {
    if (!onSave || status === "saving" || completed) return;
    setStatus("saving");
    try {
      setStatus(await onSave(photo));
    } catch {
      setStatus("error");
    }
  }

  return <dialog ref={dialog} aria-labelledby="album-save-title" onCancel={event => {
    event.preventDefault();
    if (status !== "saving") onClose();
  }} className="fixed inset-0 m-auto max-h-[92dvh] w-[min(92vw,32rem)] overflow-auto rounded-2xl bg-white p-5 text-plum shadow-xl backdrop:bg-black/60">
    <h2 id="album-save-title" className="text-xl font-bold">Lưu vào album sự kiện</h2>
    <p className="my-2 break-words text-sm">Sự kiện {photo.eventCode} · Người chụp {photo.uploaderName}</p>
    <img className="max-h-[48dvh] w-full rounded-lg bg-cream object-contain" src={photo.imageData} alt="Ảnh đã trang trí để lưu vào album" />
    <p className="my-3 text-sm" role="status">
      {!onSave && "Tính năng gửi ảnh vào album chưa được kết nối. Bạn có thể tải bản PNG về máy."}
      {status === "saving" && "Đang gửi ảnh…"}
      {status === "approved" && "Đã lưu ảnh vào album sự kiện."}
      {status === "pending" && "Đã gửi ảnh. Ảnh sẽ xuất hiện trong album sau khi được duyệt."}
      {status === "error" && "Gửi ảnh thất bại. Thiết kế vẫn còn, bạn có thể thử lại."}
      {downloadNote && <span className="mt-1 block text-xs text-plum/75">{downloadNote}</span>}
    </p>
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" autoFocus disabled={status === "saving"} onClick={onClose}>Về chỉnh sửa</button>
      <button
        type="button"
        className="px-2 text-sm font-bold underline"
        onClick={async () => {
          setDownloadNote("");
          try {
            const res = await downloadImageDataUrl(photo.imageData, `SnapBooth-${photo.eventCode}.png`);
            if (res === "opened") setDownloadNote("Trên iOS, nhấn giữ vào ảnh vừa mở và chọn 'Lưu vào Ảnh'.");
            else if (res === "downloaded" || res === "shared") setDownloadNote("Đã lưu ảnh PNG.");
          } catch {
            setDownloadNote("Không thể tải ảnh. Hãy thử lại.");
          }
        }}
      >
        Tải PNG
      </button>
      {!completed && <button type="button" className="primary" disabled={!onSave || status === "saving"} onClick={submit}>
        {!onSave ? "Chờ kết nối API" : status === "error" ? "Thử gửi lại" : "Gửi vào album"}
      </button>}
    </div>
  </dialog>;
}
