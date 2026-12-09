import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { saveAs } from "file-saver";
import { Button } from "@/components/ui/button";
import { card, navLink } from "@/components/ui/workspace";
import { fetchEventPhotos } from "@/features/camera/api";
import EventAlbum from "@/features/album/EventAlbum";
import HostModerationQueue from "./HostModerationQueue";
import type { DashboardEvent } from "./api";

export default function HostAlbum({ event }: { event: DashboardEvent }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const album = useQuery({ queryKey: ["event-photos",event.event_code], queryFn: () => fetchEventPhotos(event.event_code), enabled: open, refetchInterval: open ? 15000 : false });
  const photos = album.data ?? [];
  async function download() {
    setBusy(true); setNotice("");
    try {
      const { zipSync } = await import("fflate");
      const files: Record<string, Uint8Array> = {};
      let skipped = 0;
      for (const [index,photo] of photos.entries()) {
        setNotice(`Đang chuẩn bị ảnh ${index + 1}/${photos.length}…`);
        try {
          const response = await fetch(photo.image_url, { signal: AbortSignal.timeout(30000) });
          if (!response.ok) throw new Error();
          const blob = await response.blob();
          const extension = blob.type.split("/")[1]?.replace("jpeg","jpg").replace(/[^a-z0-9]/gi,"") || "jpg";
          files[`SnapBooth-${index + 1}.${extension}`] = new Uint8Array(await blob.arrayBuffer());
        } catch {
          skipped++;
        }
      }
      if (skipped === photos.length) throw new Error();
      const archive = zipSync(files, { level: 0 });
      saveAs(new Blob([new Uint8Array(archive).buffer], { type: "application/zip" }), event.event_code + ".zip");
      setNotice(skipped ? `Đã tạo ZIP. Bỏ qua ${skipped} ảnh không tải được.` : "Đã chuẩn bị tệp ZIP.");
    } catch { setNotice("Chưa thể tải đủ ảnh để tạo ZIP. Hãy thử lại."); }
    finally { setBusy(false); }
  }
  return <div className="mt-6 space-y-5"><section className={card}><h2 className="text-xl font-bold">Album và trình chiếu</h2>
    <div className="flex flex-wrap gap-2"><Button variant="outline" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Thu gọn album" : "Quản lý ảnh"}</Button>
    <Link className={navLink} to={"/wall/"+encodeURIComponent(event.event_code)}>Mở Live Wall</Link></div>
    {open && <><Button disabled={!photos.length || busy} onClick={download}>Tải album ZIP</Button><p role="status">{notice}</p>
    {album.isError ? <Button onClick={() => void album.refetch()}>Tải lại album</Button> : !photos.length ? <p>{album.isLoading ? "Đang tải…" : "Album chưa có ảnh."}</p> :
    <div className="rounded-xl bg-plum p-4 text-white"><EventAlbum code={event.event_code} photos={photos} canDelete={() => true} /></div>}</>}</section>
    <HostModerationQueue key={event.id} event={event} /></div>;
}
