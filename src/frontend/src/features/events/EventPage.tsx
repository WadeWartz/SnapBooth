import { lazy, Suspense, useEffect, useState } from "react";
import { ArrowRight, Camera, Heart, Images, LockKeyhole, QrCode, Sparkles } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Photo } from "@/components/Photo";
import CameraCapture from "@/features/camera/CameraCapture";
import { fetchEventPhotos, type PhotoItem } from "@/features/camera/api";
import LayoutFramePicker, { type StudioSelection } from "@/features/studio/LayoutFramePicker";

const placeholderImages = ["/landing/p1.jpg", "/landing/p2.jpg", "/landing/p3.jpg"];
const Studio = lazy(() => import("../studio/Studio"));

export default function EventPage() {
  const { code = "DEMO2026" } = useParams();
  const [nickname, setNickname] = useState("");
  const [showCamera, setShowCamera] = useState(false);
  const [showStudio, setShowStudio] = useState(false);
  const [showFabricStudio, setShowFabricStudio] = useState(false);
  const [studioSelection, setStudioSelection] = useState<StudioSelection | null>(null);
  const [albumPhotos, setAlbumPhotos] = useState<PhotoItem[]>([]);
  const [isLoadingPhotos, setIsLoadingPhotos] = useState(false);

  // Load existing photos from the database for this event
  useEffect(() => {
    async function loadPhotos() {
      try {
        setIsLoadingPhotos(true);
        const data = await fetchEventPhotos(code);
        setAlbumPhotos(data);
      } catch (err) {
        console.warn("Could not fetch photos for event:", err);
      } finally {
        setIsLoadingPhotos(false);
      }
    }
    loadPhotos();
  }, [code]);

  const handlePhotoSaved = (newPhoto: PhotoItem) => {
    setAlbumPhotos((prev) => [newPhoto, ...prev]);
  };

  if (showFabricStudio) {
    return (
      <Suspense fallback={<p className="p-8">Đang mở studio…</p>}>
        <Studio code={code} onClose={() => setShowFabricStudio(false)} />
      </Suspense>
    );
  }

  return (
    <div className="min-h-screen bg-cream">
      {/* Top Header */}
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Link to="/" className="text-lg font-extrabold text-plum">
            Snap<span className="text-brand">Booth</span>
          </Link>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-plum/60">Mã phòng:</span>
            <span className="rounded-full bg-blush px-3 py-1 text-[11px] font-extrabold tracking-widest text-brand">
              {code.toUpperCase()}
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
              Sự kiện {code.toUpperCase()}
            </h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-plum/70">
              Cùng mọi người chụp những tấm ảnh thật vui bằng camera trực tiếp trên trình duyệt và tự động lưu vào album chung của sự kiện.
            </p>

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
                  onClick={() => setShowStudio(true)}
                  disabled={!nickname.trim()}
                  className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full bg-brand text-sm font-bold text-white shadow-md hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Camera className="size-4" />
                  Mở Camera & Chụp ảnh ngay <ArrowRight className="size-4" />
                </button>

                <button
                  type="button"
                  onClick={() => setShowFabricStudio(true)}
                  disabled={!nickname.trim()}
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
            <div className="flex items-center justify-between border-b border-white/10 pb-4">
              <p className="flex items-center gap-2 text-sm font-extrabold">
                <Images className="size-4 text-brand" /> Album sự kiện trực tiếp
              </p>
              <span className="flex items-center gap-1.5 text-[11px] text-white/70">
                <span className="size-2 animate-pulse rounded-full bg-emerald-400" />
                {albumPhotos.length} ảnh đã lưu
              </span>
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
                    Chưa có ảnh nào được lưu vào database. Hãy là người đầu tiên chụp ảnh!
                  </p>
                </div>
              )}
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-xs text-white/70">
              <span className="flex items-center gap-1.5">
                <Heart className="size-3.5 text-brand" /> PostgreSQL Database
              </span>
              <span className="flex items-center gap-1.5">
                <LockKeyhole className="size-3.5" /> Chỉ trong sự kiện {code}
              </span>
            </div>

            <div className="mt-6 rounded-2xl bg-white/5 p-4 text-center">
              <QrCode className="mx-auto size-14 text-white/90" />
              <p className="mt-2 text-[11px] font-bold text-white/80">Quét mã hoặc nhập {code} để cùng tham gia</p>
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
      {showCamera && (
        <CameraCapture
          eventCode={code}
          uploaderName={nickname}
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
