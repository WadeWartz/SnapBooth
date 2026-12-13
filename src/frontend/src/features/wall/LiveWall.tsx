import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { fetchEventPhotos } from "@/features/camera/api";
import { Button } from "@/components/ui/button";

export default function LiveWall() {
  const { code = "" } = useParams();
  const album = useQuery({ queryKey: ["event-photos", code], queryFn: () => fetchEventPhotos(code), refetchInterval: 2000, refetchOnReconnect: true });
  const photos = (album.data ?? []).filter((photo) => photo.status === "approved");
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [notice, setNotice] = useState("");
  const [fullscreen, setFullscreen] = useState(false);
  const visible = Array.from({ length: Math.min(6, photos.length) }, (_, offset) => photos[(index + offset) % photos.length]);
  const joinUrl = new URL(`/join/${encodeURIComponent(code)}`, import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin).href;
  useEffect(() => {
    const changed = () => setFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener("fullscreenchange", changed);
    return () => document.removeEventListener("fullscreenchange", changed);
  }, []);
  useEffect(() => {
    if (!playing || photos.length < 2) return;
    const timer = window.setInterval(() => setIndex(i => (i + 1) % photos.length), 8000);
    return () => clearInterval(timer);
  }, [playing, photos.length]);
  useEffect(() => {
    let closed = false;
    let lock: WakeLockSentinel | undefined;
    async function acquire() {
      if (!navigator.wakeLock || document.hidden) return;
      try { const next = await navigator.wakeLock.request("screen"); if (closed) await next.release(); else lock = next; }
      catch { /* Projectors can still present without a wake lock. */ }
    }
    void acquire(); document.addEventListener("visibilitychange", acquire);
    return () => { closed = true; document.removeEventListener("visibilitychange", acquire); void lock?.release(); };
  }, []);
  return <main className="flex min-h-dvh flex-col bg-cream p-3 text-plum sm:p-5">
    <header className="mx-auto flex w-full max-w-[1920px] flex-wrap items-center justify-between gap-3 pb-3">
      <div><p className="text-xs font-bold uppercase tracking-[0.2em] text-plum/55">SnapBooth · Live Photo Wall</p>
        <h1 className="text-xl font-extrabold sm:text-2xl">{code}</h1></div>
      <div className="flex items-center gap-3 text-xs">
        <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-2 shadow-sm">
          <span className={`size-2 rounded-full ${album.isError ? "bg-red-400" : "animate-pulse bg-emerald-400"}`} />
          {album.isError ? "Mất kết nối" : "Đang đồng bộ"}
        </span>
        <Link className="font-bold text-brand underline underline-offset-4" to={"/e/"+encodeURIComponent(code)}>Về phòng</Link>
      </div>
    </header>
    <section aria-label="Ảnh trình chiếu trực tiếp" className="mx-auto grid min-h-0 w-full max-w-[1920px] flex-1 place-items-center">
      {visible.length ? <div className="wall-board w-full rounded-2xl bg-plum p-4 text-white sm:p-6">
        <div className="mb-4 flex items-center justify-between"><h2 className="text-2xl">Khoảnh khắc sự kiện {code}</h2>
          <span className="text-xs">{photos.length} ảnh</span></div>
        <div className="grid items-center gap-4 sm:grid-cols-[minmax(0,1fr)_auto]">
        <div className="grid grid-cols-2 gap-2 md:grid-cols-3">{visible.map(item =>
          <figure key={item.id} className="relative overflow-hidden rounded-lg bg-white/10">
            <img className="aspect-[16/10] w-full object-contain" src={item.image_url} alt={`Ảnh của ${item.uploader_name}`} />
            <figcaption className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-black/80 to-transparent px-3 pb-2 pt-6 text-sm font-bold">{item.uploader_name}</figcaption>
          </figure>)}</div>
        <aside className="justify-self-center rounded-xl bg-white p-3 text-center text-plum">
          <QRCodeSVG value={joinUrl} size={88} marginSize={3} title="Quét để tham gia photobooth" className="mx-auto sm:hidden" />
          <QRCodeSVG value={joinUrl} size={112} marginSize={3} title="Quét để tham gia photobooth" className="mx-auto hidden sm:block" />
          <p className="mt-1 text-[10px] font-extrabold sm:text-xs">QUÉT ĐỂ THAM GIA</p>
        </aside></div>
      </div> : <div className="grid aspect-[16/9] max-h-[76dvh] w-full place-items-center rounded-2xl border border-brand/15 bg-white p-8 text-center shadow-sm">
        <div><p className="text-2xl font-extrabold">{album.isLoading ? "Đang tải ảnh…" : album.isError ? "Chưa tải được album" : "Đang chờ ảnh được duyệt"}</p>
          <p className="mt-2 text-plum/65">Quét mã để tham gia sự kiện {code}</p>
          <QRCodeSVG value={joinUrl} size={132} marginSize={4} title="Quét để tham gia photobooth" className="mx-auto mt-5 rounded-lg bg-white p-2" />
        </div>
      </div>}
    </section>
    <footer className="mx-auto flex w-full max-w-[1920px] flex-wrap items-center justify-center gap-3 pt-3">
      <Button variant="outline" onClick={() => setPlaying(!playing)}>{playing ? "Tạm dừng" : "Tiếp tục"}</Button>
      <Button variant="outline" disabled={photos.length < 2} onClick={() => setIndex(i => (i + 1) % photos.length)}>Ảnh tiếp</Button>
      <Button onClick={async () => { try { if (document.fullscreenElement) await document.exitFullscreen(); else await document.documentElement.requestFullscreen(); } catch { setNotice("Trình duyệt chưa cho phép toàn màn hình."); } }}>{fullscreen ? "Thoát toàn màn hình" : "Toàn màn hình"}</Button>
      {album.isError && <Button onClick={() => void album.refetch()}>Kết nối lại</Button>}
      <p role="status" className="text-xs text-plum/65">{notice || (album.isError || album.fetchStatus === "paused" ? "Đang chờ kết nối lại" : "Cập nhật mỗi 2 giây")}</p>
    </footer></main>;
}
