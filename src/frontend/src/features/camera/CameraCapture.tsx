import { useEffect, useRef, useState } from "react";
import { Camera, Check, FlipHorizontal, Loader2, RefreshCw, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { uploadPhoto, type PhotoItem } from "./api";

interface CameraCaptureProps {
  eventCode: string;
  uploaderName: string;
  onPhotoSaved: (photo: PhotoItem) => void;
  onClose: () => void;
}

export default function CameraCapture({
  eventCode,
  uploaderName,
  onPhotoSaved,
  onClose,
}: CameraCaptureProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [mirrorMode, setMirrorMode] = useState<boolean>(true);
  const [countdownDuration, setCountdownDuration] = useState<number>(3);
  const [countingNumber, setCountingNumber] = useState<number | null>(null);
  const [flash, setFlash] = useState<boolean>(false);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState<boolean>(false);

  // 1. Initialize Camera Stream via WebRTC
  useEffect(() => {
    let activeStream: MediaStream | null = null;

    async function startCamera() {
      try {
        setCameraError(null);
        const mediaStream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: "user",
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
          audio: false,
        });
        activeStream = mediaStream;
        setStream(mediaStream);
        if (videoRef.current) {
          videoRef.current.srcObject = mediaStream;
        }
      } catch (err: unknown) {
        console.error("Camera access error:", err);
        setCameraError(
          "Không thể truy cập camera. Vui lòng cấp quyền camera trong cài đặt trình duyệt để tiếp tục."
        );
      }
    }

    startCamera();

    return () => {
      if (activeStream) {
        activeStream.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  // Sync stream to video element when returning from retake
  useEffect(() => {
    if (!capturedImage && stream && videoRef.current) {
      videoRef.current.srcObject = stream;
    }
  }, [capturedImage, stream]);

  // 2. Perform frame capture onto HTML5 Canvas
  const takeSnapshot = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;

    const width = video.videoWidth || 640;
    const height = video.videoHeight || 480;
    canvas.width = width;
    canvas.height = height;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    if (mirrorMode) {
      ctx.translate(width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(video, 0, 0, width, height);

    const dataUrl = canvas.toDataURL("image/jpeg", 0.9);
    setCapturedImage(dataUrl);

    // Trigger visual flash
    setFlash(true);
    setTimeout(() => setFlash(false), 200);
  };

  // 3. Initiate Countdown Timer
  const handleStartCountdown = () => {
    if (countingNumber !== null || capturedImage) return;

    setCountingNumber(countdownDuration);
    let count = countdownDuration;

    const timer = setInterval(() => {
      count -= 1;
      if (count > 0) {
        setCountingNumber(count);
      } else {
        clearInterval(timer);
        setCountingNumber(null);
        takeSnapshot();
      }
    }, 1000);
  };

  // 4. Retake Photo
  const handleRetake = () => {
    setCapturedImage(null);
  };

  // 5. Save photo to database via Backend API
  const handleSaveToAlbum = async () => {
    if (!capturedImage || isSaving) return;

    try {
      setIsSaving(true);
      const savedPhoto = await uploadPhoto({
        eventCode,
        uploaderName: uploaderName || "Khách tham gia",
        imageData: capturedImage,
        layoutType: "single",
      });

      toast.success("Đã lưu ảnh vào album sự kiện thành công!");
      onPhotoSaved(savedPhoto);
      onClose();
    } catch (err: unknown) {
      console.error("Save photo error:", err);
      toast.error("Không thể lưu ảnh vào database. Vui lòng thử lại!");
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm animate-in fade-in">
      <div className="relative flex w-full max-w-2xl flex-col overflow-hidden rounded-3xl bg-neutral-900 text-white shadow-2xl">
        {/* Header Bar */}
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-4">
          <div className="flex items-center gap-2">
            <span className="grid size-8 place-items-center rounded-lg bg-brand text-white">
              <Camera className="size-4" />
            </span>
            <div>
              <h3 className="text-sm font-extrabold">SnapBooth Camera 3.4</h3>
              <p className="text-[11px] text-white/60">Người chụp: <span className="font-bold text-brand">{uploaderName}</span></p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-2 text-white/60 hover:bg-white/10 hover:text-white"
            aria-label="Đóng camera"
          >
            <X className="size-5" />
          </button>
        </div>

        {/* Viewfinder Area */}
        <div className="relative aspect-4/3 w-full overflow-hidden bg-black">
          {/* Flash Effect */}
          {flash && (
            <div className="absolute inset-0 z-30 bg-white opacity-90 transition-opacity duration-200" />
          )}

          {/* Countdown Overlay */}
          {countingNumber !== null && (
            <div className="absolute inset-0 z-20 flex items-center justify-center bg-black/40">
              <span className="scale-110 text-8xl font-black text-white drop-shadow-lg transition-transform duration-300">
                {countingNumber}
              </span>
            </div>
          )}

          {/* Error State */}
          {cameraError ? (
            <div className="flex h-full flex-col items-center justify-center p-6 text-center">
              <Camera className="size-12 text-red-400" />
              <p className="mt-3 text-sm font-semibold text-red-200">{cameraError}</p>
            </div>
          ) : capturedImage ? (
            /* Review Captured Photo */
            <img
              src={capturedImage}
              alt="Ảnh vừa chụp"
              className="h-full w-full object-cover"
            />
          ) : (
            /* Live Camera Stream */
            <video
              ref={videoRef}
              playsInline
              autoPlay
              muted
              className={`h-full w-full object-cover ${mirrorMode ? "scale-x-[-1]" : ""}`}
            />
          )}

          {/* Hidden Canvas for Frame Capture */}
          <canvas ref={canvasRef} className="hidden" />

          {/* Live Indicator */}
          {!capturedImage && !cameraError && (
            <div className="absolute top-4 left-4 z-10 flex items-center gap-1.5 rounded-full bg-black/60 px-3 py-1 text-[11px] font-bold text-white backdrop-blur-md">
              <span className="size-2 animate-ping rounded-full bg-red-500" />
              LIVE PREVIEW
            </div>
          )}
        </div>

        {/* Controls Footer */}
        <div className="flex flex-col gap-4 border-t border-white/10 bg-neutral-950 p-5">
          {!capturedImage ? (
            /* Controls for Live View */
            <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
              {/* Countdown Selection */}
              <div className="flex items-center gap-1 rounded-xl bg-white/10 p-1 text-xs">
                <span className="px-2 font-bold text-white/50">Hẹn giờ:</span>
                {[3, 5, 10].map((sec) => (
                  <button
                    key={sec}
                    type="button"
                    onClick={() => setCountdownDuration(sec)}
                    disabled={countingNumber !== null}
                    className={`rounded-lg px-2.5 py-1 font-extrabold transition-colors ${
                      countdownDuration === sec
                        ? "bg-brand text-white"
                        : "text-white/70 hover:bg-white/10"
                    }`}
                  >
                    {sec}s
                  </button>
                ))}
              </div>

              {/* Snap Button */}
              <button
                type="button"
                onClick={handleStartCountdown}
                disabled={countingNumber !== null || !!cameraError}
                className="group relative flex size-16 items-center justify-center rounded-full bg-brand text-white shadow-lg transition-transform active:scale-95 disabled:opacity-50"
              >
                <div className="size-12 rounded-full border-2 border-white group-hover:scale-105" />
                <span className="sr-only">Chụp ảnh</span>
              </button>

              {/* Mirror Toggle */}
              <button
                type="button"
                onClick={() => setMirrorMode((prev) => !prev)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition-colors ${
                  mirrorMode ? "bg-white/20 text-white" : "bg-white/10 text-white/60"
                }`}
              >
                <FlipHorizontal className="size-4" />
                {mirrorMode ? "Đang lật gương" : "Gốc"}
              </button>
            </div>
          ) : (
            /* Controls for Photo Review */
            <div className="flex items-center justify-between gap-3">
              <button
                type="button"
                onClick={handleRetake}
                disabled={isSaving}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-white/10 py-3 text-sm font-bold text-white hover:bg-white/20"
              >
                <RefreshCw className="size-4" /> Chụp lại
              </button>
              <button
                type="button"
                onClick={handleSaveToAlbum}
                disabled={isSaving}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-brand py-3 text-sm font-bold text-white shadow-md hover:bg-brand-dark disabled:opacity-50"
              >
                {isSaving ? (
                  <>
                    <Loader2 className="size-4 animate-spin" /> Đang lưu CSDL...
                  </>
                ) : (
                  <>
                    <Check className="size-4" /> Lưu vào album
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
