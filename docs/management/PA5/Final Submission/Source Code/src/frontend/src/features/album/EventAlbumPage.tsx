import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { QRCodeSVG } from "qrcode.react";
import { ArrowLeft, Camera } from "lucide-react";
import { Button } from "@/components/ui/button";
import EventAlbum from "./EventAlbum";
import { fetchEventPhotos } from "@/features/camera/api";
import { closedMessage, lookupEvent } from "@/features/join/api";
import { useGuestStore } from "@/stores/guestStore";

export default function EventAlbumPage() {
  const code = (useParams().code ?? "").trim().toUpperCase();
  const event = useQuery({ queryKey: ["public-event", code], queryFn: ({ signal }) => lookupEvent(code, signal) });
  const album = useQuery({
    queryKey: ["event-photos", code],
    queryFn: () => fetchEventPhotos(code),
    enabled: Boolean(event.data),
    refetchInterval: 15000,
    refetchOnReconnect: true,
  });
  const guestSession = useGuestStore((state) => state.sessions[event.data?.id ?? ""]);
  const inviteUrl = new URL(`/join/${encodeURIComponent(code)}`, import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin);

  if (event.isPending) return <main className="grid min-h-screen place-items-center bg-cream"><p role="status">Đang tải album sự kiện…</p></main>;
  if (event.isError || !event.data) return <main className="grid min-h-screen place-items-center bg-cream p-5">
    <section className="max-w-md rounded-3xl bg-white p-7 text-center">
      <h1 className="text-xl font-extrabold">Không tải được album</h1>
      <p className="my-3 text-sm">Kiểm tra mã sự kiện hoặc kết nối rồi thử lại.</p>
      <Button variant="outline" onClick={() => void event.refetch()}>Thử lại</Button>
      <Link to="/join" className="mt-4 block font-bold text-brand">Nhập mã khác</Link>
    </section>
  </main>;

  const closed = closedMessage(event.data);
  const photos = (album.data ?? []).filter((photo) => photo.status === "approved");
  return <main className="min-h-screen bg-cream px-4 py-6 text-plum sm:px-8 sm:py-10">
    <div className="mx-auto max-w-7xl">
      <Link to={`/e/${encodeURIComponent(code)}`} className="inline-flex items-center gap-2 text-sm font-bold text-brand">
        <ArrowLeft size={16} /> Về phòng sự kiện
      </Link>
      <header className="mt-4 border-b border-plum/10 pb-4">
        <div>
          <p className="text-xs font-extrabold uppercase tracking-widest text-brand">Album sự kiện</p>
          <h1 className="mt-2 break-words text-3xl font-extrabold sm:text-4xl">{event.data.title}</h1>
          {event.data.description && <p className="mt-2 max-w-2xl text-sm text-plum/70">{event.data.description}</p>}
          <p className="mt-3 text-sm font-bold">{photos.length} ảnh được công khai</p>
          <div className="mt-4 flex flex-wrap gap-2">
            {!closed && <Link to={`/e/${encodeURIComponent(code)}`} className="inline-flex min-h-11 items-center gap-2 rounded-full bg-brand px-5 text-sm font-bold text-white">
              <Camera size={16} /> Tham gia chụp
            </Link>}
            {album.isError && <Button variant="outline" onClick={() => void album.refetch()}>Tải lại ảnh</Button>}
          </div>
          {closed && <p className="mt-3 text-sm text-plum/60">{closed}</p>}
        </div>

      </header>

      <div className="mt-6 grid items-start gap-5 sm:grid-cols-[minmax(0,1fr)_auto]"><section aria-labelledby="album-heading" className="min-w-0">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div><h2 id="album-heading" className="text-xl font-extrabold">Khoảnh khắc của mọi người</h2>
            <p className="mt-1 text-sm text-plum/65">Chọn ảnh để xem bản đầy đủ, tải xuống hoặc chia sẻ.</p></div>
          <span className="text-sm text-plum/70">{album.isFetching ? "Đang cập nhật…" : "Album trực tiếp"}</span>
        </div>
        {album.isError ? <p role="alert">Chưa tải được ảnh. Hãy thử tải lại.</p>
          : album.isPending ? <p role="status">Đang tải ảnh…</p>
          : photos.length === 0 ? <div className="rounded-2xl border border-dashed border-brand/25 p-10 text-center">
            <p className="text-lg font-bold">Sự kiện chưa có ảnh được duyệt</p>
            <p className="mt-2 text-sm text-plum/65">Hãy là người đầu tiên tham gia và lưu lại khoảnh khắc.</p>
          </div>
          : <EventAlbum code={code} photos={photos} reportToken={guestSession?.token} />}
      </section>
        <aside className="self-start justify-self-center rounded-xl border border-brand/25 bg-white p-4 text-center shadow-sm sm:sticky sm:top-6">
          <QRCodeSVG value={inviteUrl.href} size={144} marginSize={4}
            title={`Quét để tham gia sự kiện ${code}`} className="rounded-lg bg-white" />
          <p className="mt-2 text-xs font-bold">Quét để tham gia sự kiện</p>
          <p className="font-mono text-sm font-extrabold tracking-widest">{code}</p>
        </aside>
      </div>
    </div>
  </main>;
}
