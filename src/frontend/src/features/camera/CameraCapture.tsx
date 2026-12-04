import { useEffect, useRef, useState } from "react";
import {
  Camera,
  Check,
  Download,
  FlipHorizontal,
  Loader2,
  RefreshCw,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { getErrorMessage } from "@/features/auth/api";
import { uploadPhoto, type PhotoItem } from "./api";
import {
  composePhoto,
  type PhotoFilter,
} from "./photoComposition";
import type { StudioSelection } from "@/features/studio/LayoutFramePicker";

interface CameraCaptureProps {
  eventCode: string;
  eventId?: string;
  guestToken: string;
  guestSessionId?: string;
  uploaderName: string;
  selection: StudioSelection | null;
  onPhotoSaved: (photo: PhotoItem) => void;
  onClose: () => void;
}

const FILTERS: { id: PhotoFilter; label: string }[] = [
  { id: "original", label: "Tự nhiên" },
  { id: "warm", label: "Ấm áp" },
  { id: "monochrome", label: "Đen trắng" },
];

const DEFAULT_LAYOUT = {
  id: "single" as const,
  name: "Single photo",
  description: "One landscape photo",
  capture_count: 1,
  width: 1200,
  height: 900,
  columns: 1,
  rows: 1,
};

export default function CameraCapture({
  eventCode,
  eventId,
  guestToken,
  guestSessionId,
  uploaderName,
  selection,
  onPhotoSaved,
  onClose,
}: CameraCaptureProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const countdownTimerRef = useRef<number | null>(null);
  const layout = selection?.layout ?? DEFAULT_LAYOUT;
  const frame = selection?.frame ?? null;

  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [mirrorMode, setMirrorMode] = useState(true);
  const [countdownDuration, setCountdownDuration] = useState(3);
  const [countingNumber, setCountingNumber] = useState<number | null>(null);
  const [flash, setFlash] = useState(false);
  const [capturedShots, setCapturedShots] = useState<string[]>([]);
  const [isEditor, setIsEditor] = useState(false);
  const [selectedFilter, setSelectedFilter] = useState<PhotoFilter>("original");
  const [editedImage, setEditedImage] = useState<string | null>(null);
  const [isComposing, setIsComposing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    let activeStream: MediaStream | null = null;
    let active = true;

    async function startCamera() {
      try {
        if (!navigator.mediaDevices?.getUserMedia) {
          throw new Error("Camera API is unavailable.");
        }
        const mediaStream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: "user",
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
          audio: false,
        });
        if (!active) {
          mediaStream.getTracks().forEach((track) => track.stop());
          return;
        }
        activeStream = mediaStream;
        setStream(mediaStream);
        if (videoRef.current) videoRef.current.srcObject = mediaStream;
      } catch (error: unknown) {
        console.error("Camera access error:", error);
        if (active) {
          setCameraError(
            "Không thể truy cập camera. Vui lòng cấp quyền camera trong cài đặt trình duyệt để tiếp tục.",
          );
        }
      }
    }

    void startCamera();
    return () => {
      active = false;
      if (countdownTimerRef.current) clearInterval(countdownTimerRef.current);
      activeStream?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  useEffect(() => {
    if (!isEditor && stream && videoRef.current) {
      videoRef.current.srcObject = stream;
    }
  }, [isEditor, stream]);

  useEffect(() => {
    let active = true;
    if (!isEditor || capturedShots.length !== layout.capture_count) return;

    setIsComposing(true);
    setEditedImage(null);
    composePhoto(
      capturedShots,
      layout,
      frame?.file_url ?? null,
      selectedFilter,
    )
      .then((image) => {
        if (active) setEditedImage(image);
      })
      .catch((error: unknown) => {
        console.error("Photo composition error:", error);
        if (active) toast.error(error instanceof Error ? error.message : "Không thể tạo ảnh.");
      })
      .finally(() => {
        if (active) setIsComposing(false);
      });

    return () => {
      active = false;
    };
  }, [capturedShots, frame?.file_url, isEditor, layout, selectedFilter]);

  const takeSnapshot = (): string | null => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth || !video.videoHeight) {
      toast.error("Camera chưa sẵn sàng. Vui lòng đợi rồi thử lại.");
      return null;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      toast.error("Trình duyệt không thể chụp ảnh.");
      return null;
    }
    if (mirrorMode) {
      context.translate(canvas.width, 0);
      context.scale(-1, 1);
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    setFlash(true);
    window.setTimeout(() => setFlash(false), 200);
    return canvas.toDataURL("image/jpeg", 0.9);
  };

  const handleStartCountdown = () => {
    if (countingNumber !== null || isEditor || capturedShots.length >= layout.capture_count) return;

    let count = countdownDuration;
    setCountingNumber(count);
    countdownTimerRef.current = window.setInterval(() => {
      count -= 1;
      if (count > 0) {
        setCountingNumber(count);
        return;
      }
      if (countdownTimerRef.current) clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
      setCountingNumber(null);

      const shot = takeSnapshot();
      if (!shot) return;
      const nextShots = [...capturedShots, shot];
      setCapturedShots(nextShots);
      if (nextShots.length === layout.capture_count) setIsEditor(true);
    }, 1000);
  };

  const handleRetake = () => {
    setCapturedShots([]);
    setEditedImage(null);
    setSelectedFilter("original");
    setIsEditor(false);
  };

  const handleSaveToAlbum = async () => {
    if (!editedImage || isSaving || isComposing) return;

    try {
      setIsSaving(true);
      const savedPhoto = await uploadPhoto({
        eventCode,
        eventId,
        guestToken,
        guestSessionId,
        uploaderName: uploaderName || "Khách tham gia",
        imageData: editedImage,
        layoutType: layout.id,
        canvasMetadata: {
          frame_id: frame?.id ?? null,
          filter: selectedFilter,
        },
      });
      toast.success("Đã lưu ảnh vào album sự kiện!");
      onPhotoSaved(savedPhoto);
      onClose();
    } catch (error: unknown) {
      console.error("Save photo error:", error);
      toast.error(getErrorMessage(error));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDownload = () => {
    if (!editedImage) return;
    const link = document.createElement("a");
    link.href = editedImage;
    link.download = `snapbooth-${layout.id}-${Date.now()}.jpg`;
    link.click();
  };

  const currentShot = Math.min(capturedShots.length + 1, layout.capture_count);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
      <div className="relative flex max-h-[95vh] w-full max-w-3xl flex-col overflow-hidden rounded-3xl bg-neutral-900 text-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="grid size-9 place-items-center rounded-xl bg-brand"><Camera className="size-4" /></span>
            <div>
              <h3 className="text-sm font-extrabold">{isEditor ? "Photo Editor" : "Camera Capture"}</h3>
              <p className="text-[11px] text-white/60">
                {layout.name} · {uploaderName}
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng camera" className="rounded-full p-2 text-white/60 hover:bg-white/10 hover:text-white">
            <X className="size-5" />
          </button>
        </div>

        <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-auto bg-black p-3">
          {flash && <div className="absolute inset-0 z-30 bg-white opacity-90" />}
          {countingNumber !== null && (
            <div className="absolute inset-0 z-20 grid place-items-center bg-black/40">
              <span className="text-8xl font-black">{countingNumber}</span>
            </div>
          )}

          {cameraError ? (
            <div role="alert" className="max-w-md p-6 text-center text-sm font-semibold text-red-200">{cameraError}</div>
          ) : isEditor ? (
            isComposing || !editedImage ? (
              <div className="flex items-center gap-2 text-sm text-white/70"><Loader2 className="size-4 animate-spin" /> Đang tạo bản xem trước...</div>
            ) : (
              <img
                src={editedImage}
                alt="Ảnh đã chỉnh sửa"
                className="max-h-[65vh] max-w-full object-contain"
              />
            )
          ) : (
            <>
              <video
                ref={videoRef}
                playsInline
                autoPlay
                muted
                className={`max-h-[68vh] w-full object-contain ${mirrorMode ? "scale-x-[-1]" : ""}`}
              />
              <div className="absolute left-4 top-4 rounded-full bg-black/60 px-3 py-1 text-[11px] font-bold">
                Ảnh {currentShot}/{layout.capture_count}
              </div>
            </>
          )}
          <canvas ref={canvasRef} className="hidden" />
        </div>

        <div className="border-t border-white/10 bg-neutral-950 p-4 sm:p-5">
          {isEditor ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-center gap-2">
                {FILTERS.map((filter) => (
                  <button
                    type="button"
                    key={filter.id}
                    aria-pressed={selectedFilter === filter.id}
                    onClick={() => setSelectedFilter(filter.id)}
                    className={`rounded-full px-4 py-2 text-xs font-bold ${
                      selectedFilter === filter.id ? "bg-brand text-white" : "bg-white/10 text-white/70 hover:bg-white/20"
                    }`}
                  >
                    {filter.label}
                  </button>
                ))}
              </div>
              <div className="flex gap-3">
                <button type="button" onClick={handleRetake} disabled={isSaving} className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-white/10 py-3 text-sm font-bold hover:bg-white/20 disabled:opacity-50">
                  <RefreshCw className="size-4" /> Chụp lại
                </button>
                <button type="button" onClick={handleDownload} disabled={!editedImage || isComposing} className="inline-flex items-center justify-center gap-2 rounded-2xl bg-white/10 px-4 py-3 text-sm font-bold hover:bg-white/20 disabled:opacity-50">
                  <Download className="size-4" /><span className="sr-only sm:not-sr-only">Tải ảnh</span>
                </button>
                <button type="button" onClick={handleSaveToAlbum} disabled={isSaving || isComposing || !editedImage} className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-brand py-3 text-sm font-bold shadow-md hover:bg-brand-dark disabled:opacity-50">
                  {isSaving ? <><Loader2 className="size-4 animate-spin" /> Đang lưu...</> : <><Check className="size-4" /> Lưu vào album</>}
                </button>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
              <div className="flex items-center gap-1 rounded-xl bg-white/10 p-1 text-xs">
                <span className="px-2 font-bold text-white/50">Hẹn giờ:</span>
                {[3, 5, 10].map((seconds) => (
                  <button
                    type="button"
                    key={seconds}
                    onClick={() => setCountdownDuration(seconds)}
                    disabled={countingNumber !== null}
                    className={`rounded-lg px-2.5 py-1 font-extrabold ${
                      countdownDuration === seconds ? "bg-brand text-white" : "text-white/70 hover:bg-white/10"
                    }`}
                  >
                    {seconds}s
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={handleStartCountdown}
                disabled={countingNumber !== null || !!cameraError}
                aria-label={`Chụp ảnh ${currentShot}`}
                className="grid size-16 place-items-center rounded-full bg-brand text-white shadow-lg transition-transform active:scale-95 disabled:opacity-50"
              >
                <span className="size-12 rounded-full border-2 border-white" />
              </button>
              <button type="button" onClick={() => setMirrorMode((previous) => !previous)} className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold ${mirrorMode ? "bg-white/20" : "bg-white/10 text-white/60"}`}>
                <FlipHorizontal className="size-4" /> {mirrorMode ? "Đang lật gương" : "Gốc"}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
