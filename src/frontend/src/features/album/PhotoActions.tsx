import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmAction, input } from "@/components/ui/workspace";
import { getErrorMessage } from "@/features/auth/api";
import { removeGuestPhoto, reportPhoto } from "./moderationApi";

export default function PhotoActions({ shareUrl, canDelete, photoId, eventCode, reportToken, onDeleted }: {
  shareUrl: string; canDelete: boolean; photoId: string; eventCode: string; reportToken?: string; onDeleted: () => void;
}) {
  const client = useQueryClient();
  const [panel, setPanel] = useState<"share" | "report">();
  const [reason, setReason] = useState("");
  const [notice, setNotice] = useState("");
  const [sending, setSending] = useState(false);
  const [reported, setReported] = useState(false);
  const [deleting, setDeleting] = useState(false);
  return <section className="mt-3 space-y-3"><div className="flex flex-wrap gap-2">
    <Button variant="outline" aria-expanded={panel === "share"} onClick={() => setPanel(panel === "share" ? undefined : "share")}>Chia sẻ ảnh</Button>
    {reportToken && !reported && <Button variant="outline" aria-expanded={panel === "report"} onClick={() => setPanel(panel === "report" ? undefined : "report")}>Báo cáo ảnh</Button>}
    {canDelete && <ConfirmAction
      label={reportToken ? "Gỡ ảnh của tôi" : "Gỡ ảnh"}
      description={reportToken ? "Ảnh sẽ bị gỡ khỏi album công khai của sự kiện." : "Thao tác gỡ ảnh của Host đang chờ API backend."}
      onConfirm={async () => {
        if (!reportToken) {
          setNotice("Chức năng gỡ ảnh cho Host sẽ khả dụng sau khi kết nối API.");
          return;
        }
        setDeleting(true);
        setNotice("");
        let removed = false;
        try {
          await removeGuestPhoto(photoId, reportToken);
          await client.invalidateQueries({ queryKey: ["event-photos", eventCode] });
          toast.success("Đã gỡ ảnh khỏi album.");
          removed = true;
        } catch (error) {
          setNotice(`Chưa gỡ được ảnh: ${getErrorMessage(error)}`);
        } finally {
          setDeleting(false);
        }
        if (removed) onDeleted();
      }} />}
    </div>
    {panel === "share" && <div className="space-y-2"><QRCodeSVG value={shareUrl} marginSize={4} title="Mã QR mở ảnh" />
      <input className={input} readOnly aria-label="Liên kết ảnh" value={shareUrl} onFocus={e => e.target.select()} />
      <Button onClick={async () => { try { await navigator.clipboard.writeText(shareUrl); toast.success("Đã sao chép liên kết."); } catch { setNotice("Hãy chọn và sao chép liên kết ở trên."); } }}>Sao chép liên kết</Button></div>}
    {panel === "report" && reportToken && <form className="space-y-2" onSubmit={async e => {
      e.preventDefault();
      if (!reason.trim() || sending) return;
      setSending(true);
      setNotice("");
      try {
        await reportPhoto(photoId, reportToken, reason.trim());
        setReported(true);
        setPanel(undefined);
        setNotice("Đã gửi báo cáo để Admin xem xét.");
      } catch (error) {
        setNotice(`Chưa gửi được báo cáo: ${getErrorMessage(error)}`);
      } finally {
        setSending(false);
      }
    }}>
      <label>Lý do báo cáo<textarea required minLength={3} maxLength={500} className={input} value={reason} onChange={e => setReason(e.target.value)} /></label>
      <Button disabled={!reason.trim() || sending}>{sending ? "Đang gửi…" : "Gửi báo cáo"}</Button>
      <Button type="button" variant="outline" disabled={sending} onClick={() => { setPanel(undefined); setReason(""); setNotice(""); }}>Hủy báo cáo</Button></form>}
    {deleting && <p role="status" className="text-sm">Đang gỡ ảnh khỏi album…</p>}
    <p role="status" className="text-sm">{notice}</p></section>;
}
