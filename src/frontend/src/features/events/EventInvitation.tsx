import { QRCodeSVG } from "qrcode.react";
import { useRef, useState } from "react";
import { saveAs } from "file-saver";
import { ConfirmAction } from "@/components/ui/workspace";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export default function EventInvitation({ code, qrUrl }: { code: string; qrUrl?: string }) {
  const svg = useRef<SVGSVGElement>(null);
  const qrDialog = useRef<HTMLDialogElement>(null);
  const [failed, setFailed] = useState("");
  const [note, setNote] = useState("");
  const origin = import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin;
  const inviteUrl = new URL(`/join/${encodeURIComponent(code)}`, origin);
  const link = inviteUrl.href;
  const codeInput = useRef<HTMLInputElement>(null);
  const linkInput = useRef<HTMLInputElement>(null);

  function downloadQr() {
    if (!svg.current) return;
    const copy = svg.current.cloneNode(true) as SVGSVGElement;
    copy.removeAttribute("style");
    copy.removeAttribute("class");
    copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    saveAs(new Blob([copy.outerHTML], { type: "image/svg+xml;charset=utf-8" }), "SnapBooth-" + code + ".svg");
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
        <Button variant="outline" onClick={downloadQr}>Tải QR</Button>
        <Button variant="outline" onClick={() => qrDialog.current?.showModal()}>Xem QR lớn</Button>
        <ConfirmAction label="Tạo lại QR" description="Yêu cầu tạo lại mã QR cho lời mời này?" onConfirm={() => setNote("Tạo lại mã QR đang chờ kết nối máy chủ.")} />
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
        <Button variant="outline" onClick={downloadQr}>Tải QR</Button>
        <Button onClick={() => void copy(linkInput.current)}>Sao chép liên kết</Button>
      </div>
    </dialog>
  </>;
}
