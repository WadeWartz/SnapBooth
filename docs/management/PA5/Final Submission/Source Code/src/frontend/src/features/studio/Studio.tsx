import { useEffect, useRef, useState } from "react";
import { Camera, FlipHorizontal2, Images, Timer } from "lucide-react";
import "./studio.css";
import Editor, { type EditorDraft } from "./Editor";
import type { LayoutId } from "./api";
import type { StudioSelection } from "./LayoutFramePicker";
import type { SaveToAlbum } from "./AlbumSaveDialog";
import { geometry, layouts, type Layout } from "./layout";

interface StudioProps {
  code: string;
  selection: StudioSelection;
  initialPhotos?: string[];
  uploadOnly?: boolean;
  uploaderName: string;
  onSaveToAlbum?: SaveToAlbum;
  allowedLayouts: string[];
  countdown: number;
  onClose: () => void;
}
const layoutIds: Record<Layout, LayoutId> = { strip: "1x4", grid: "2x2", single: "single", polaroid: "polaroid" };
const layoutById: Record<LayoutId, Layout> = { "1x4": "strip", "2x2": "grid", single: "single", polaroid: "polaroid" };
type CountdownSeconds = 3 | 5 | 10;

export default function Studio({ code, selection, initialPhotos, uploadOnly = false, uploaderName, onSaveToAlbum, allowedLayouts, countdown, onClose }: StudioProps) {
  const permitted = (Object.keys(layouts) as Layout[]).filter((key) => allowedLayouts.includes(layoutIds[key]));
  const [selected, setLayout] = useState<Layout>(layoutById[selection.layout.id]);
  const layout = permitted.includes(selected) ? selected : permitted[0];
  const [photos, setPhotos] = useState<string[]>(() => initialPhotos ?? []);
  const [editing, setEditing] = useState(Boolean(initialPhotos?.length));
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [mirrored, setMirrored] = useState(true);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [countdownSeconds, setCountdownSeconds] = useState<CountdownSeconds>(() =>
    countdown === 3 || countdown === 10 ? countdown : 5,
  );
  const [retakeIndex, setRetakeIndex] = useState<number | null>(null);
  const [retakeCount, setRetakeCount] = useState(0);
  const timer = useRef<number | undefined>(undefined);
  const counting = remaining !== null;
  const video = useRef<HTMLVideoElement>(null);
  const draft = useRef<EditorDraft | null>(null);
  const urls = useRef<string[]>([]);
  const count = geometry(layout).slots.length;
  const complete = photos.length >= count;
  const cameraOpen = !complete || retakeIndex !== null;
  useEffect(() => () => urls.current.forEach(url => URL.revokeObjectURL(url)), []);
  useEffect(() => () => window.clearInterval(timer.current), []);

  useEffect(() => {
    if (editing || uploadOnly || !cameraOpen) return;
    let closed = false;
    let stream: MediaStream | undefined;
    setReady(false);
    setError("");
    async function open() {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
        if (closed) stream.getTracks().forEach(track => track.stop());
        else if (video.current) video.current.srcObject = stream;
      } catch {
        if (!closed) setError("Hãy cấp quyền camera hoặc chọn ảnh từ máy.");
      }
    }
    void open();
    return () => { closed = true; stream?.getTracks().forEach(track => track.stop()); };
  }, [editing, cameraOpen]);

  function capture() {
    const source = video.current;
    if (!source?.videoWidth || source.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) {
      setError("Chưa có hình từ camera. Hãy thử lại hoặc chọn ảnh từ máy.");
      return;
    }
    const shot = document.createElement("canvas");
    shot.width = source.videoWidth;
    shot.height = source.videoHeight;
    const ctx = shot.getContext("2d");
    if (!ctx) return;
    if (mirrored) {
      ctx.translate(shot.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(source, 0, 0);
    return shot.toDataURL("image/jpeg", 0.92);
  }

  function cancelCountdown() {
    window.clearInterval(timer.current);
    timer.current = undefined;
    setRemaining(null);
  }

  function startCountdown(duration: number, shots: number) {
    if (!ready || timer.current !== undefined || shots <= 0) return;
    let shotsLeft = shots;
    let deadline = performance.now() + duration * 1000;
    setError("");
    setRemaining(duration);
    timer.current = window.setInterval(() => {
      const seconds = Math.ceil((deadline - performance.now()) / 1000);
      if (seconds > 0) setRemaining(seconds);
      else {
        try {
          const photo = capture();
          if (!photo) return cancelCountdown();
          if (retakeIndex !== null) {
            setPhotos(current => current.map((item, index) => index === retakeIndex ? photo : item));
            setRetakeIndex(null);
            return cancelCountdown();
          }
          setPhotos(current => [...current, photo]);
          shotsLeft -= 1;
          if (shotsLeft === 0) return cancelCountdown();
          deadline = performance.now() + duration * 1000;
          setRemaining(duration);
        } catch {
          cancelCountdown();
          setError("Không chụp được ảnh. Hãy thử lại hoặc chọn ảnh từ máy.");
        }
      }
    }, 100);
  }

  function retakePhoto(index: number) {
    if (retakeCount >= 3 || counting || !photos[index]) return;
    setError("");
    if (complete) setReady(false);
    setRetakeCount(current => current + 1);
    setRetakeIndex(index);
  }

  if (editing) return <main className="booth editor-page"><Editor layout={layout} layoutId={layoutIds[layout]} photos={photos} code={code}
    uploaderName={uploaderName} initialFrame={selection.frame} onSaveToAlbum={onSaveToAlbum} draft={draft} onBack={() => setEditing(false)} /></main>;
  return <main className="booth">
    <header><button onClick={onClose}>← Phòng sự kiện</button><strong>SnapBooth · {code}</strong></header>
      <h1>{uploadOnly ? "Tải ảnh lên để chỉnh sửa" : "Camera Studio"}</h1>
      <div className="studio-grid"><section className="worktop">
        {uploadOnly ? (
          <div className="flex min-h-[320px] flex-col items-center justify-center gap-4 rounded-2xl border-2 border-dashed border-brand/30 bg-blush/40 p-6 text-center">
            <Images size={40} className="text-brand" />
            <p className="text-sm font-bold text-plum">
              {photos.length < count
                ? `Cần chọn ${count} ảnh cho bố cục ${layouts[layout].name} (còn thiếu ${count - photos.length} ảnh). Bạn có thể chọn nhiều ảnh cùng lúc hoặc chọn từng ảnh.`
                : `Đã chọn đủ ${count}/${count} ảnh! Bấm "Tiếp tục trang trí" hoặc chọn lại ảnh mới.`}
            </p>
            <label className="upload cursor-pointer">
              <Images size={17} /> {photos.length >= count ? "Chọn lại ảnh từ máy" : `Chọn ảnh từ máy (${photos.length}/${count})`}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                multiple={count > 1}
                onChange={(e) => {
                  const selectedFiles = Array.from(e.target.files ?? []);
                  if (!selectedFiles.length) return;
                  const base = photos.length >= count ? [] : photos;
                  const remainingSlots = Math.max(1, count - base.length);
                  const added = selectedFiles.slice(0, remainingSlots).map((file) => URL.createObjectURL(file));
                  urls.current.push(...added);
                  const next = [...base, ...added].slice(0, count);
                  setPhotos(next);
                  if (next.length >= count) setEditing(true);
                  e.target.value = "";
                }}
              />
            </label>
          </div>
        ) : cameraOpen ? <div className="camera-preview"><video ref={video} autoPlay playsInline muted onLoadedData={() => setReady(true)} className={mirrored ? "viewfinder mirrored" : "viewfinder"} />
          {counting && <output className="camera-countdown" aria-label="Số giây còn lại">{remaining}</output>}
        </div> :
          <img className="viewfinder review" src={photos[count - 1]} alt="Ảnh vừa chọn" />}
        {error && !uploadOnly && cameraOpen && <p role="alert">{error}</p>}
        {!uploadOnly && cameraOpen && <div className="camera-settings">
          <label className="choices">
            <Timer size={17} />
            <span>Đếm ngược</span>
            <select
              aria-label="Thời gian đếm ngược"
              value={countdownSeconds}
              disabled={counting}
              onChange={(event) => {
                const value = Number(event.target.value);
                if (value === 3 || value === 5 || value === 10) setCountdownSeconds(value);
              }}
            >
              {[3, 5, 10].map((seconds) => <option key={seconds} value={seconds}>{seconds} giây</option>)}
            </select>
          </label>
          <button className="mirror-toggle" disabled={counting} aria-pressed={mirrored} onClick={() => setMirrored(!mirrored)}><FlipHorizontal2 size={17}/> Lật gương</button>
          {retakeIndex === null && <button className="primary" disabled={!ready || counting} onClick={() => startCountdown(countdownSeconds, count - photos.length)}>
            <Camera size={17} /> Chụp liên tiếp
          </button>}
        </div>}
        {!uploadOnly && cameraOpen && <div className="choices"><button className="primary" disabled={!ready && !counting} onClick={counting ? cancelCountdown : () => startCountdown(countdownSeconds, 1)}><Camera size={17}/> {counting ? "Dừng chụp" : retakeIndex === null ? "Chụp 1 ảnh" : `Chụp lại ảnh ${retakeIndex + 1}`}</button>
          <label className="upload"><Images size={17}/> Chọn ảnh từ máy<input type="file" disabled={counting} accept="image/jpeg,image/png,image/webp" multiple onChange={e => {
            const files = Array.from(e.target.files ?? []).slice(0, retakeIndex !== null ? 1 : count - photos.length);
            const added = files.map(file => URL.createObjectURL(file));
            urls.current.push(...added);
            if (retakeIndex !== null && added[0]) {
              setPhotos(current => current.map((photo, index) => index === retakeIndex ? added[0] : photo));
              setRetakeIndex(null);
            } else setPhotos(current => [...current, ...added]);
            e.target.value = "";
          }}/></label></div>}
      </section><aside><h2>Bố cục ảnh</h2><div className="choices">
        {permitted.map(key => <button key={key} disabled={counting} aria-pressed={key === layout} onClick={() => setLayout(key)}>{layouts[key].name}</button>)}
      </div><h2>Ảnh đã chọn · {Math.min(count, photos.length)}/{count}</h2>
      <p className="text-xs text-plum/65" role="status">
        Khung: {selection.frame?.name ?? "Không dùng khung"}{!uploadOnly ? ` · Còn ${Math.max(0, 3 - retakeCount)} lượt chụp lại` : ""}
      </p>
      <div className="strip-preview" style={{ gridTemplateColumns: "repeat(" + layouts[layout].cols + ", 1fr)" }}>
        {geometry(layout).slots.map((_, i) => photos[i] ? <div key={i} className="grid gap-1">
          <button type="button" disabled={counting} aria-label={"Xóa ảnh " + (i + 1)} onClick={() => setPhotos(photos.filter((__, j) => j !== i))}>
            <img src={photos[i]} alt={"Ảnh " + (i + 1)} />
          </button>
          {uploadOnly ? (
            <button type="button" onClick={() => setPhotos(photos.filter((__, j) => j !== i))} className="!px-1 !py-1 text-[10px]">
              Xóa ảnh {i + 1}
            </button>
          ) : (
            <button type="button" disabled={counting || retakeCount >= 3} onClick={() => retakePhoto(i)} className="!px-1 !py-1 text-[10px]">
              Chụp lại ảnh {i + 1}
            </button>
          )}
        </div> : <span key={i}>{i + 1}</span>)}
      </div><button className="primary" disabled={!complete} onClick={() => setEditing(true)}>Tiếp tục trang trí →</button></aside></div>
  </main>;
}
