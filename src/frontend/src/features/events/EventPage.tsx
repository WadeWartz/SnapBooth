import { lazy, Suspense, useEffect, useState } from "react";
import { ArrowRight, Camera, Heart, Images, LockKeyhole, Sparkles } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import axios from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { closedMessage, lookupEvent, updateGuestNickname, type PublicEvent } from "@/features/join/api";
import GuestWelcome from "@/features/join/GuestWelcome";
import GuestNickname from "@/features/join/GuestNickname";
import { useGuestStore } from "@/stores/guestStore";
import { Link, useParams } from "react-router-dom";
import { Logo } from "@/components/Logo";
import { Photo } from "@/components/Photo";
import CameraCapture from "@/features/camera/CameraCapture";
import EventAlbum from "@/features/album/EventAlbum";
import { fetchEventPhotos, uploadPhoto, type PhotoItem } from "@/features/camera/api";
import LayoutFramePicker, { type StudioSelection } from "@/features/studio/LayoutFramePicker";

const placeholderImages = ["/landing/p1.jpg", "/landing/p2.jpg", "/landing/p3.jpg"];
const Studio = lazy(() => import("../studio/Studio"));

type EventPanel =
  | "room"
  | "camera-picker"
  | "fabric-picker"
  | "upload-picker"
  | { workflow: "camera"; selection: StudioSelection }
  | { workflow: "fabric"; selection: StudioSelection; photos?: string[]; uploadOnly?: boolean };

export default function EventPage() {
  const code = (useParams().code ?? "").trim().toUpperCase();
  const query = useQuery({
    queryKey: ["public-event", code],
    queryFn: ({ signal }) => lookupEvent(code, signal),
  });
  if (query.data && !query.isError) return <EventRoom key={query.data.id} event={query.data} />;
  const missing = axios.isAxiosError(query.error) && query.error.response?.status === 404;
  return (
    <main className="grid min-h-screen place-items-center bg-blush px-5">
      <section className="w-full max-w-md rounded-3xl bg-white p-7 text-center shadow-sm">
        {query.isError ? <>
          <h1 className="text-xl font-extrabold">{missing ? "Không tìm thấy sự kiện" : "Không thể tải thông tin sự kiện"}</h1>
          <p className="my-3 text-sm">{missing ? "Kiểm tra lại mã hoặc liên kết mà bạn nhận được." : "Kiểm tra kết nối và thử lại."}</p>
          {!missing && <Button variant="outline" onClick={() => void query.refetch()}>Thử lại</Button>}
          <Link to="/join" className="block p-2 font-bold text-brand">Nhập lại mã sự kiện</Link>
        </> : <p role="status">Đang tìm sự kiện…</p>}
      </section>
    </main>
  );
}

function EventRoom({ event }: { event: PublicEvent }) {
  const code = event.event_code;
  const customInvitation = code.toUpperCase() === "948RJX3P";
  const AlbumPanel = customInvitation ? "details" : "section";
  const client = useQueryClient();
  const session = useGuestStore((s) => s.sessions[event.id]);
  const setLocalNickname = useGuestStore((s) => s.setLocalNickname);
  const forget = useGuestStore((s) => s.forget);
  const closed = closedMessage(event);
  const canShoot = !closed && session && session.expiresAt > Date.now();
  useEffect(() => {
    if (!session) return;
    const timer = window.setTimeout(() => forget(event.id, session.token), Math.max(0, session.expiresAt - Date.now()));
    return () => clearTimeout(timer);
  }, [session, event.id, forget]);
  const [panel, setPanel] = useState<EventPanel>("room");
  const { data: albumPhotos = [], isLoading: isLoadingPhotos, isError: albumError } = useQuery({
    queryKey: ["event-photos", code],
    queryFn: () => fetchEventPhotos(code),
    refetchInterval: 15000,
    refetchOnReconnect: true,
  });

  const handlePhotoSaved = (newPhoto: PhotoItem) => {
    if (session) useGuestStore.getState().rememberPhoto(event.id, session.token, newPhoto.id);
    if (newPhoto.status === "approved") void client.invalidateQueries({ queryKey: ["event-photos", code] });
  };

  if (typeof panel === "object" && panel.workflow === "fabric" && canShoot) {
    return (
      <Suspense fallback={<p className="p-8">Đang mở studio…</p>}>
        <Studio
          code={code}
          selection={panel.selection}
          initialPhotos={panel.photos}
          uploadOnly={panel.uploadOnly}
          uploaderName={session.localNickname ?? session.nickname}
          allowedLayouts={event.allowed_layouts}
          countdown={event.countdown_sec}
          onSaveToAlbum={async (submission) => {
            const saved = await uploadPhoto({
              guestToken: session.token,
              imageData: submission.imageData,
              layoutType: submission.layout,
              canvasMetadata: {
                frame_id: panel.selection.frame?.id ?? null,
                filter: "original",
              },
            });
            handlePhotoSaved(saved);
            return saved.status === "pending" ? "pending" : "approved";
          }}
          onClose={() => setPanel("room")}
        />
      </Suspense>
    );
  }

  return (
    <div className={customInvitation ? "event-invitation-theme min-h-screen bg-cream" : "min-h-screen bg-cream"}>
      {/* Top Header */}
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          {customInvitation ? <Logo /> : <Link to="/" className="text-lg font-extrabold text-plum">Snap<span className="text-brand">Booth</span></Link>}
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-plum/60">Mã phòng:</span>
            <span className="rounded-full bg-blush px-3 py-1 text-[11px] font-extrabold tracking-widest text-brand">
              {code.toUpperCase()}
            </span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className={customInvitation ? "mx-auto max-w-lg space-y-5 px-4 py-6 sm:py-10" : "mx-auto max-w-6xl px-5 py-10"}>
        <div className={customInvitation ? "space-y-5" : "grid gap-8 lg:grid-cols-[1fr_0.85fr] lg:items-start"}>
          <section className={customInvitation ? "overflow-hidden rounded-2xl border border-black/5 bg-white shadow-lg" : undefined}>
            {customInvitation ? (
            <header className="welcome-cover flex min-h-44 flex-col justify-end p-6 text-white">
              <p className="text-xs font-bold uppercase tracking-widest">Photobooth Studio</p>
              <h1 className="mt-1 break-words text-3xl font-extrabold">{event.title}</h1>
            </header>
            ) : <>
              <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Bạn được mời tham gia photobooth</p>
              <h1 className="mt-3 text-4xl font-extrabold tracking-tight md:text-5xl">{event.title}</h1>
              <p className="mt-3 max-w-lg text-sm leading-relaxed text-plum/70">{event.description}</p>
            </>}
            <div className={customInvitation ? "p-6" : "mt-7 rounded-3xl bg-blush p-6 shadow-sm"}>
              {customInvitation ? <>
                <h2 className="text-center text-2xl font-bold">Chào mừng bạn đến với sự kiện</h2>
                {event.description && <p className="mt-2 text-center text-sm text-plum/70">{event.description}</p>}
              </> : <div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-xl bg-white text-brand shadow-sm"><Camera className="size-5" /></span>
                <div><p className="text-sm font-extrabold">Photobooth Studio</p><p className="text-xs text-plum/60">Chọn bố cục, khung, chụp ảnh và chỉnh sửa trước khi lưu.</p></div></div>}
              {closed ? (
                <div className="mt-4 space-y-2"><p role="status">{closed}</p>
                  <div className="flex flex-wrap items-center gap-3">
                    <Button variant="outline" onClick={() => void client.invalidateQueries({ queryKey: ["public-event", code] })}>
                      Kiểm tra lại
                    </Button>
                    <Link to="/join" className="text-sm font-bold text-brand">Nhập mã sự kiện khác</Link>
                  </div>
                </div>
              ) : !canShoot ? <GuestWelcome event={event} onEnter={() => setPanel("camera-picker")} /> : (
              <div className="mt-5 space-y-3">
                <GuestNickname nickname={session.localNickname ?? session.nickname}
                  onSave={async name => {
                    await updateGuestNickname(session.token, name);
                    setLocalNickname(event.id, session.token, name);
                  }} />
                <button
                  type="button"
                  onClick={() => setPanel("camera-picker")}
                  className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full bg-brand text-sm font-bold text-white shadow-md hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Camera className="size-4" />
                  Mở Camera & Chụp ảnh ngay <ArrowRight className="size-4" />
                </button>

                <button
                  type="button"
                  onClick={() => setPanel("fabric-picker")}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full border border-brand/30 bg-white text-sm font-bold text-brand hover:bg-brand/5 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Sparkles className="size-4" />
                  Mở Fabric.js Photo Editor Studio <ArrowRight className="size-4" />
                </button>

                <button
                  type="button"
                  onClick={() => setPanel("upload-picker")}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full border border-plum/15 bg-white text-sm font-bold text-plum hover:bg-white/80 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Images className="size-4 text-brand" />
                  Tải ảnh từ máy lên để chỉnh sửa <ArrowRight className="size-4" />
                </button>
              </div>)}

              <div className="mt-4 flex flex-wrap justify-center gap-4 border-t border-black/10 pt-4 text-sm font-bold text-brand">
                <Link to={`/e/${encodeURIComponent(code)}/album`}>Xem album sự kiện</Link>
                <Link to="/join">Nhập mã khác</Link>
              </div>
            </div>
          </section>

          {/* Right Column: Live Event Album */}
          <AlbumPanel open={customInvitation && Boolean(new URLSearchParams(location.search).get("photo"))} className={customInvitation ? "rounded-2xl bg-plum p-5 text-white" : "rounded-3xl bg-plum p-6 text-white shadow-lg"}>
            {customInvitation && <summary className="cursor-pointer font-bold">Ảnh và mã QR sự kiện</summary>}
            <div className="flex items-center justify-between border-b border-white/10 pb-4">
              <p className="flex items-center gap-2 text-sm font-extrabold">
                <Images className="size-4 text-brand" /> Album sự kiện trực tiếp
              </p>
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1.5 text-[11px] text-white/70">
                  <span className="size-2 animate-pulse rounded-full bg-emerald-400" />
                  {albumPhotos.length} ảnh đã lưu
                </span>
                <Link to={`/e/${encodeURIComponent(code)}/album`} className="text-xs font-bold text-white underline underline-offset-4">
                  Xem album
                </Link>
              </div>
            </div>

            {/* Photo Gallery Grid */}
            <div className="mt-5">
              {albumError ? <p role="alert">Chưa tải được album sự kiện.</p> : isLoadingPhotos ? (
                <div className="flex h-48 items-center justify-center text-xs text-white/50">
                  Đang tải ảnh trong album...
                </div>
              ) : albumPhotos.length > 0 ? (
                <EventAlbum code={code} photos={albumPhotos} reportToken={session?.token}
                  canDelete={photo => Boolean(session?.photoIds?.includes(photo.id))} />
              ) : (
                <div className="space-y-3">
                  <div className="grid grid-cols-3 gap-2 opacity-50">
                    {placeholderImages.map((src, index) => (
                      <Photo key={index} src={src} className="aspect-square rounded-xl" />
                    ))}
                  </div>
                  <p className="text-center text-xs text-white/60">
                    Chưa có ảnh nào được lưu vào album. Hãy là người đầu tiên chụp ảnh!
                  </p>
                </div>
              )}
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-xs text-white/70">
              <span className="flex items-center gap-1.5">
                <Heart className="size-3.5 text-brand" /> Album sự kiện
              </span>
              <span className="flex items-center gap-1.5">
                <LockKeyhole className="size-3.5" /> Chỉ trong sự kiện {code}
              </span>
            </div>

            <div className="mt-6 rounded-2xl bg-white/5 p-4 text-center">
              <QRCodeSVG value={new URL(`/join/${encodeURIComponent(code)}`, import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin).href}
                size={96} marginSize={4} title="QR tham gia sự kiện" className="mx-auto bg-white" />
              <p className="mt-2 text-[11px] font-bold text-white/80">Quét mã hoặc nhập {code} để cùng tham gia</p>
            </div>
          </AlbumPanel>
        </div>
      </main>

      {(panel === "camera-picker" || panel === "fabric-picker" || panel === "upload-picker") && canShoot && (
        <LayoutFramePicker
          allowedLayouts={event.allowed_layouts}
          onContinue={(selection) => setPanel({
            workflow: panel === "camera-picker" ? "camera" : "fabric",
            selection,
            ...(panel === "upload-picker" ? { uploadOnly: true } : {}),
          })}
          onClose={() => setPanel("room")}
        />
      )}

      {typeof panel === "object" && panel.workflow === "camera" && canShoot
        && event.allowed_layouts.includes(panel.selection.layout.id) && (
        <CameraCapture
          guestToken={session.token}
          code={code}
          countdownDuration={event.countdown_sec}
          uploaderName={session.localNickname ?? session.nickname}
          onExpired={() => forget(event.id, session.token)}
          onClosed={() => void client.invalidateQueries({ queryKey: ["public-event", code] })}
          selection={panel.selection}
          onPhotoSaved={handlePhotoSaved}
          onDecorate={photos => setPanel({ workflow: "fabric", selection: panel.selection, photos })}
          onClose={() => setPanel("room")}
        />
      )}
    </div>
  );
}
