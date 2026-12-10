import { lazy, Suspense, useEffect, useState } from "react";
import { ArrowRight, Camera, Download, FolderDown, Heart, Images, Loader2, LockKeyhole, QrCode, Sparkles, Trash2 } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Logo } from "@/components/Logo";
import { Photo } from "@/components/Photo";
import { getErrorMessage, updateGuestNickname } from "@/features/auth/api";
import CameraCapture from "@/features/camera/CameraCapture";
import {
  deletePhoto,
  downloadEventAlbumZip,
  downloadIndividualPhoto,
  fetchEventPhotos,
  type AlbumDownloadOperation,
  type PhotoItem,
} from "@/features/camera/api";
import LayoutFramePicker, { type StudioSelection } from "@/features/studio/LayoutFramePicker";
import { useAuthStore } from "@/stores/authStore";
import {
  getPublicEventByCode,
  joinEventAsGuest,
  loadGuestSession,
  saveGuestSession,
  type GuestSessionInfo,
  type PublicEvent,
} from "./api";

const placeholderImages = ["/landing/p1.jpg", "/landing/p2.jpg", "/landing/p3.jpg"];
const Studio = lazy(() => import("../studio/Studio"));

export default function EventPage() {
  const { code = "" } = useParams();
  const normalizedCode = code.trim().toUpperCase();
  const hostToken = useAuthStore((s) => s.token);
  const authUser = useAuthStore((s) => s.user);
  const isHost = Boolean(hostToken && authUser?.role === "host");

  const [eventInfo, setEventInfo] = useState<PublicEvent | null>(null);
  const [eventError, setEventError] = useState<string | null>(null);
  const [guestSession, setGuestSession] = useState<GuestSessionInfo | null>(() =>
    normalizedCode ? loadGuestSession(normalizedCode) : null,
  );
  const [nickname, setNickname] = useState(() =>
    normalizedCode ? loadGuestSession(normalizedCode)?.nickname ?? "" : "",
  );
  const [isJoining, setIsJoining] = useState(false);

  const [showCamera, setShowCamera] = useState(false);
  const [showStudio, setShowStudio] = useState(false);
  const [showFabricStudio, setShowFabricStudio] = useState(false);
  const [studioSelection, setStudioSelection] = useState<StudioSelection | null>(null);
  const [albumPhotos, setAlbumPhotos] = useState<PhotoItem[]>([]);
  const [isLoadingPhotos, setIsLoadingPhotos] = useState(false);
  const [downloadingPhotoId, setDownloadingPhotoId] = useState<string | null>(null);
  const [deletingPhotoId, setDeletingPhotoId] = useState<string | null>(null);
  const [isDownloadingZip, setIsDownloadingZip] = useState(false);
  const [zipProgress, setZipProgress] = useState<AlbumDownloadOperation | null>(null);

  // Sync guest session when navigating between event codes
  useEffect(() => {
    const existing = normalizedCode ? loadGuestSession(normalizedCode) : null;
    setGuestSession(existing);
    setNickname(existing?.nickname ?? "");
  }, [normalizedCode]);

  // Fetch public event details by code
  useEffect(() => {
    if (!normalizedCode) return;
    let active = true;
    setEventError(null);
    getPublicEventByCode(normalizedCode)
      .then((info) => {
        if (active) setEventInfo(info);
      })
      .catch((err) => {
        if (active) {
          setEventInfo(null);
          setEventError(getErrorMessage(err));
        }
      });
    return () => {
      active = false;
    };
  }, [normalizedCode]);

  // Load existing photos when either a Guest token or Host token is available
  useEffect(() => {
    if (!normalizedCode) return;
    const activeToken = guestSession?.token;
    if (!activeToken && !hostToken) return;

    let active = true;
    async function loadPhotos() {
      try {
        setIsLoadingPhotos(true);
        const data = await fetchEventPhotos(normalizedCode, activeToken);
        if (active) setAlbumPhotos(data);
      } catch (err) {
        console.warn("Could not fetch photos for event:", err);
      } finally {
        if (active) setIsLoadingPhotos(false);
      }
    }
    loadPhotos();
    return () => {
      active = false;
    };
  }, [normalizedCode, guestSession?.token, hostToken]);

  const ensureGuestSession = async (): Promise<GuestSessionInfo | null> => {
    const trimmed = nickname.trim();
    if (!trimmed) {
      toast.error("Vui lòng nhập biệt danh trước khi tham gia.");
      return null;
    }

    if (
      guestSession &&
      guestSession.eventCode.toUpperCase() === normalizedCode &&
      guestSession.nickname.toLowerCase() === trimmed.toLowerCase()
    ) {
      return guestSession;
    }

    try {
      setIsJoining(true);
      if (guestSession && guestSession.eventCode.toUpperCase() === normalizedCode) {
        try {
          const updated = await updateGuestNickname(guestSession.token, trimmed);
          const nextSession: GuestSessionInfo = {
            ...guestSession,
            token: updated.access_token,
            nickname: updated.nickname,
          };
          saveGuestSession(nextSession);
          setGuestSession(nextSession);
          return nextSession;
        } catch {
          // Fallback to creating a fresh guest session if old guest token expired
        }
      }
      const session = await joinEventAsGuest(normalizedCode, trimmed);
      setGuestSession(session);
      return session;
    } catch (err) {
      toast.error(getErrorMessage(err));
      return null;
    } finally {
      setIsJoining(false);
    }
  };

  const handleOpenCameraFlow = async () => {
    const session = await ensureGuestSession();
    if (session) setShowStudio(true);
  };

  const handleOpenFabricStudio = async () => {
    const session = await ensureGuestSession();
    if (session) setShowFabricStudio(true);
  };

  const handlePhotoSaved = (newPhoto: PhotoItem) => {
    setAlbumPhotos((prev) => [newPhoto, ...prev]);
  };

  const handleDownloadPhoto = async (photo: PhotoItem) => {
    try {
      setDownloadingPhotoId(photo.id);
      await downloadIndividualPhoto(photo.id, guestSession?.token);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setDownloadingPhotoId(null);
    }
  };

  const handleDeletePhoto = async (photo: PhotoItem) => {
    if (!window.confirm(`Xóa ảnh của "${photo.uploader_name}" khỏi album sự kiện?`)) return;
    try {
      setDeletingPhotoId(photo.id);
      await deletePhoto(photo.id, isHost ? undefined : guestSession?.token);
      setAlbumPhotos((prev) => prev.filter((item) => item.id !== photo.id));
      toast.success("Đã xóa ảnh khỏi album.");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setDeletingPhotoId(null);
    }
  };

  const handleDownloadAlbumZip = async () => {
    if (!normalizedCode) return;
    try {
      setIsDownloadingZip(true);
      setZipProgress(null);
      const result = await downloadEventAlbumZip(normalizedCode, (op) => setZipProgress(op));
      if (result.partial && result.skipped_photos > 0) {
        toast.warning(`Đã tải album ZIP (bỏ qua ${result.skipped_photos} ảnh không khả dụng).`);
      } else {
        toast.success(`Đã tải xuống trọn bộ album (${result.processed_photos} ảnh).`);
      }
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setIsDownloadingZip(false);
      setZipProgress(null);
    }
  };

  if (showFabricStudio) {
    return (
      <Suspense fallback={<p className="p-8">Đang mở studio…</p>}>
        <Studio
          code={normalizedCode}
          guestSession={guestSession}
          onPhotoSaved={handlePhotoSaved}
          onClose={() => setShowFabricStudio(false)}
        />
      </Suspense>
    );
  }

  const canCapture = Boolean(nickname.trim()) && !isJoining && !eventError && (eventInfo ? eventInfo.is_accepting_guests : true);

  return (
    <div className="min-h-screen bg-cream">
      {/* Top Header */}
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Logo />
          <div className="flex items-center gap-3">
            {hostToken && (
              <Link to="/dashboard" className="text-xs font-bold text-plum/70 hover:text-brand">
                Quản lý sự kiện
              </Link>
            )}
            <span className="text-xs font-bold text-plum/60">Mã phòng:</span>
            <span className="rounded-full bg-blush px-3 py-1 text-[11px] font-extrabold tracking-widest text-brand">
              {normalizedCode}
            </span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl px-5 py-10">
        <div className="grid gap-8 lg:grid-cols-[1fr_0.85fr] lg:items-start">
          {/* Left Column: Event Invitation & Camera Access */}
          <section>
            <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">
              Bạn được mời tham gia photobooth
            </p>
            <h1 className="mt-3 text-4xl font-extrabold tracking-tight md:text-5xl">
              {eventInfo?.title ?? `Sự kiện ${normalizedCode}`}
            </h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-plum/70">
              {eventInfo?.description ??
                "Cùng mọi người chụp những tấm ảnh thật vui bằng camera trực tiếp trên trình duyệt và tự động lưu vào album chung của sự kiện."}
            </p>

            {eventError && (
              <div className="mt-5 rounded-2xl border border-red-200 bg-red-50 p-4 text-xs font-semibold text-red-700">
                Không tìm thấy sự kiện <strong>{normalizedCode}</strong>: {eventError}
              </div>
            )}

            {eventInfo && !eventInfo.is_accepting_guests && (
              <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs font-semibold text-amber-800">
                Sự kiện hiện đang ở trạng thái <strong>{eventInfo.status}</strong> và tạm ngừng nhận khách mới.
              </div>
            )}

            <div className="mt-7 rounded-3xl bg-blush p-6 shadow-sm">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-white text-brand shadow-sm">
                  <Camera className="size-5" />
                </span>
                <div>
                  <p className="text-sm font-extrabold">Photobooth Studio</p>
                  <p className="text-xs text-plum/60">Chọn bố cục, khung, chụp ảnh và chỉnh sửa trước khi lưu.</p>
                </div>
              </div>

              <div className="mt-5 space-y-3">
                <div>
                  <label htmlFor="nickname" className="block text-xs font-extrabold text-plum">
                    Biệt danh của bạn trong sự kiện
                  </label>
                  <input
                    id="nickname"
                    value={nickname}
                    onChange={(event) => setNickname(event.target.value)}
                    placeholder="Ví dụ: Hoàng Vui Vẻ, Minh Đẹp Trai..."
                    className="mt-2 h-11 w-full rounded-xl border border-black/10 bg-white px-3.5 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
                  />
                </div>

                <button
                  type="button"
                  onClick={handleOpenCameraFlow}
                  disabled={!canCapture}
                  className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full bg-brand text-sm font-bold text-white shadow-md hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isJoining ? (
                    <>
                      <Loader2 className="size-4 animate-spin" /> Đang vào phòng…
                    </>
                  ) : (
                    <>
                      <Camera className="size-4" /> Mở Camera & Chụp ảnh ngay <ArrowRight className="size-4" />
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={handleOpenFabricStudio}
                  disabled={!canCapture}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full border border-brand/30 bg-white text-sm font-bold text-brand hover:bg-brand/5 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Sparkles className="size-4" />
                  Mở Fabric.js Photo Editor Studio <ArrowRight className="size-4" />
                </button>
              </div>

              <p className="mt-4 flex items-center gap-1.5 text-xs text-plum/60">
                <Sparkles className="size-3.5 text-brand" />
                Không cần đăng nhập. Ảnh đã chỉnh sửa được lưu vào album sự kiện.
              </p>
            </div>
          </section>

          {/* Right Column: Live Event Album */}
          <section className="rounded-3xl bg-plum p-6 text-white shadow-lg">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-4">
              <p className="flex items-center gap-2 text-sm font-extrabold">
                <Images className="size-4 text-brand" /> Album sự kiện trực tiếp
              </p>
              <div className="flex items-center gap-2.5">
                <span className="flex items-center gap-1.5 text-[11px] text-white/70">
                  <span className="size-2 animate-pulse rounded-full bg-emerald-400" />
                  {albumPhotos.length} ảnh đã lưu
                </span>
                {isHost && albumPhotos.length > 0 && (
                  <button
                    type="button"
                    disabled={isDownloadingZip}
                    onClick={handleDownloadAlbumZip}
                    className="inline-flex items-center gap-1.5 rounded-full bg-brand px-3 py-1 text-[11px] font-bold text-white transition-colors hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isDownloadingZip ? (
                      <>
                        <Loader2 className="size-3 animate-spin" />
                        {zipProgress && zipProgress.total_photos > 0
                          ? `Đang nén ${zipProgress.processed_photos}/${zipProgress.total_photos}`
                          : "Đang nén ZIP…"}
                      </>
                    ) : (
                      <>
                        <FolderDown className="size-3" /> Tải ZIP
                      </>
                    )}
                  </button>
                )}
              </div>
            </div>

            {/* Photo Gallery Grid */}
            <div className="mt-5">
              {isLoadingPhotos ? (
                <div className="flex h-48 items-center justify-center text-xs text-white/50">
                  Đang tải ảnh từ database...
                </div>
              ) : albumPhotos.length > 0 ? (
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {albumPhotos.map((photo) => (
                    <div
                      key={photo.id}
                      className="group relative overflow-hidden rounded-2xl bg-black/40 ring-1 ring-white/10"
                    >
                      <img
                        src={photo.image_url}
                        alt={`Ảnh của ${photo.uploader_name}`}
                        className="aspect-square w-full object-cover transition-transform group-hover:scale-105"
                      />
                      <div className="absolute top-2 right-2 flex items-center gap-1 transition-opacity sm:opacity-0 sm:group-hover:opacity-100 sm:focus-within:opacity-100">
                        <button
                          type="button"
                          onClick={() => handleDownloadPhoto(photo)}
                          disabled={downloadingPhotoId === photo.id}
                          title="Tải ảnh gốc"
                          aria-label={`Tải ảnh của ${photo.uploader_name}`}
                          className="grid size-7 place-items-center rounded-full bg-black/60 text-white backdrop-blur-xs hover:bg-brand disabled:opacity-60"
                        >
                          {downloadingPhotoId === photo.id ? (
                            <Loader2 className="size-3.5 animate-spin" />
                          ) : (
                            <Download className="size-3.5" />
                          )}
                        </button>
                        {(isHost || guestSession) && (
                          <button
                            type="button"
                            onClick={() => handleDeletePhoto(photo)}
                            disabled={deletingPhotoId === photo.id}
                            title="Xóa ảnh"
                            aria-label={`Xóa ảnh của ${photo.uploader_name}`}
                            className="grid size-7 place-items-center rounded-full bg-black/60 text-white backdrop-blur-xs hover:bg-red-600 disabled:opacity-60"
                          >
                            {deletingPhotoId === photo.id ? (
                              <Loader2 className="size-3.5 animate-spin" />
                            ) : (
                              <Trash2 className="size-3.5" />
                            )}
                          </button>
                        )}
                      </div>
                      <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 via-black/40 to-transparent p-2 text-left">
                        <p className="truncate text-[10px] font-bold text-white">{photo.uploader_name}</p>
                        <p className="text-[9px] text-white/60">
                          {new Date(photo.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="grid grid-cols-3 gap-2 opacity-50">
                    {placeholderImages.map((src, index) => (
                      <Photo key={index} src={src} className="aspect-square rounded-xl" />
                    ))}
                  </div>
                  <p className="text-center text-xs text-white/60">
                    {guestSession || hostToken
                      ? "Chưa có ảnh nào được lưu vào database. Hãy là người đầu tiên chụp ảnh!"
                      : "Nhập biệt danh và bấm vào phòng chụp để xem & lưu ảnh vào album."}
                  </p>
                </div>
              )}
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-xs text-white/70">
              <span className="flex items-center gap-1.5">
                <Heart className="size-3.5 text-brand" /> PostgreSQL Database
              </span>
              <span className="flex items-center gap-1.5">
                <LockKeyhole className="size-3.5" /> Chỉ trong sự kiện {normalizedCode}
              </span>
            </div>

            <div className="mt-6 rounded-2xl bg-white/5 p-4 text-center">
              <QrCode className="mx-auto size-14 text-white/90" />
              <p className="mt-2 text-[11px] font-bold text-white/80">
                Quét mã hoặc nhập {normalizedCode} để cùng tham gia
              </p>
            </div>
          </section>
        </div>
      </main>

      {showStudio && (
        <LayoutFramePicker
          onContinue={(selection) => {
            setStudioSelection(selection);
            setShowStudio(false);
            setShowCamera(true);
          }}
          onClose={() => setShowStudio(false)}
        />
      )}

      {/* Camera Capture and Photo Editor */}
      {showCamera && guestSession && (
        <CameraCapture
          eventCode={normalizedCode}
          eventId={guestSession.eventId}
          guestToken={guestSession.token}
          guestSessionId={guestSession.sessionId}
          uploaderName={guestSession.nickname}
          selection={studioSelection}
          onPhotoSaved={handlePhotoSaved}
          onClose={() => {
            setShowCamera(false);
            setStudioSelection(null);
          }}
        />
      )}
    </div>
  );
}
