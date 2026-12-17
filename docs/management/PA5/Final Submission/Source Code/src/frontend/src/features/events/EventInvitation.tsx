import { QRCodeSVG } from "qrcode.react";
import { useRef, useState } from "react";
import { ConfirmAction } from "@/components/ui/workspace";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { downloadImageBlob } from "@/lib/download";

export default function EventInvitation({
  code,
  qrUrl,
  onRegenerateQr,
  regenerating = false,
}: {
  code: string;
  qrUrl?: string;
  onRegenerateQr?: () => Promise<void> | void;
  regenerating?: boolean;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const qrDialog = useRef<HTMLDialogElement>(null);
  const [failed, setFailed] = useState("");
  const [note, setNote] = useState("");
  const origin = import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin;
  const inviteUrl = new URL(`/join/${encodeURIComponent(code)}`, origin);
  const link = inviteUrl.href;
  const codeInput = useRef<HTMLInputElement>(null);
  const linkInput = useRef<HTMLInputElement>(null);

  async function downloadQr() {
    if (!svg.current) return;
    const copy = svg.current.cloneNode(true) as SVGSVGElement;
    copy.removeAttribute("style");
    copy.removeAttribute("class");
    copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const svgBlob = new Blob([copy.outerHTML], { type: "image/svg+xml;charset=utf-8" });
    const svgUrl = URL.createObjectURL(svgBlob);
    try {
      const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const image = new Image();
        image.onload = () => resolve(image);
        image.onerror = () => reject(new Error("QR render failed"));
        image.src = svgUrl;
      });
      const size = 512;
      const canvas = document.createElement("canvas");
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("No 2D context");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, size, size);
      ctx.drawImage(img, 0, 0, size, size);
      const pngBlob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
      if (!pngBlob) throw new Error("PNG export failed");
      const res = await downloadImageBlob(pngBlob, `SnapBooth-QR-${code}.png`);
      if (res === "opened") {
        toast.info("Trên iOS, hãy nhấn giữ vào ảnh QR vừa mở và chọn 'Lưu vào Ảnh'.");
      } else if (res !== "cancelled") {
        toast.success("Đã tải mã QR dạng PNG.");
      }
    } catch {
      toast.error("Không thể xuất mã QR PNG. Hãy thử lại.");
    } finally {
      URL.revokeObjectURL(svgUrl);
    }
  }

  async function copy(input: HTMLInputElement | null) {
    if (!input) return;
    try {
      if (navigator.clipboard) {
        await navigator.clipboard.writeText(input.value);
      } else {
        input.focus();
        input.select();
        if (!document.execCommand("copy")) throw new Error();
      }
      toast.success(input === codeInput.current ? "Đã sao chép mã sự kiện." : "Đã sao chép liên kết.");
    } catch {
      input.focus();
      input.select();
      toast.error("Hãy dùng lệnh sao chép của thiết bị cho nội dung đã chọn.");
    }
  }

  return <>
    <section aria-labelledby="invite-title" className="rounded-3xl bg-plum p-6 text-white shadow-sm">
      <h2 id="invite-title" className="text-xl font-extrabold">Mời khách tham gia</h2>
      {qrUrl && failed !== qrUrl && <img src={qrUrl} alt="Mã QR mời khách" onError={() => setFailed(qrUrl)} className="mx-auto my-5 size-44 rounded-xl bg-white object-contain" />}
      <QRCodeSVG ref={svg} style={qrUrl && failed !== qrUrl ? { display: "none" } : undefined} value={link} size={180} marginSize={4} title={`Mã QR tham gia sự kiện ${code}`} 
        className="mx-auto my-5 rounded-xl bg-white" />
      <input ref={codeInput} aria-label="Mã sự kiện" readOnly value={code} onFocus={(e) => e.target.select()}
        className="w-full bg-transparent text-center font-mono text-2xl font-bold tracking-widest" />
      <label htmlFor="invite-link" className="mb-1.5 mt-5 block text-xs font-bold">Liên kết tham gia</label>
      <Input ref={linkInput} id="invite-link" readOnly value={link} onFocus={(e) => e.target.select()} className="text-plum" />
      {["localhost", "127.0.0.1", "[::1]"].includes(inviteUrl.hostname) && (
        <p className="mt-2 text-xs">Để quét từ điện thoại, hãy mở Dashboard bằng địa chỉ mạng LAN hoặc tên miền của ứng dụng.</p>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="outline" onClick={() => void downloadQr()}>Tải QR (PNG)</Button>
        <Button variant="outline" onClick={() => qrDialog.current?.showModal()}>Xem QR lớn</Button>
        {onRegenerateQr && (
          <ConfirmAction
            label={regenerating ? "Đang tạo lại QR…" : "Tạo lại QR"}
            description="Tạo lại ảnh mã QR mới cho lời mời này?"
            onConfirm={async () => {
              setNote("");
              await onRegenerateQr();
              setFailed("");
            }}
          />
        )}
        <Button variant="outline" onClick={() => void copy(codeInput.current)}>Sao chép mã</Button>
        <Button variant="outline" onClick={() => void copy(linkInput.current)}>Sao chép liên kết</Button>
      </div>
      {note && <p role="status" className="mt-2 text-sm">{note}</p>}
    </section>
    <dialog
      ref={qrDialog}
      aria-labelledby="invite-qr-title"
      className="m-auto w-[min(92vw,28rem)] rounded-3xl bg-white p-6 text-plum shadow-xl backdrop:bg-black/60"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 id="invite-qr-title" className="text-xl font-extrabold">Mã QR sự kiện</h2>
          <p className="mt-1 font-mono text-sm font-bold tracking-widest">{code}</p>
        </div>
        <form method="dialog"><button autoFocus aria-label="Đóng mã QR" className="rounded-full px-3 py-2 hover:bg-blush">Đóng</button></form>
      </div>
      {qrUrl && failed !== qrUrl
        ? <img src={qrUrl} alt={`Mã QR tham gia sự kiện ${code}`} onError={() => setFailed(qrUrl)} className="mx-auto my-5 size-64 rounded-xl bg-white object-contain" />
        : <QRCodeSVG value={link} size={256} marginSize={4} title={`Mã QR tham gia sự kiện ${code}`} className="mx-auto my-5 rounded-xl bg-white" />}
      <p className="break-all text-center text-sm text-plum/70">{link}</p>
      <div className="mt-4 flex flex-wrap justify-center gap-2">
        <Button variant="outline" onClick={() => void downloadQr()}>Tải QR (PNG)</Button>
        <Button onClick={() => void copy(linkInput.current)}>Sao chép liên kết</Button>
      </div>
    </dialog>
  </>;
}
