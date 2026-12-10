import { useEffect, useRef, useState } from "react";
import { Camera, FlipHorizontal2, Images, Timer } from "lucide-react";
import type { PhotoItem } from "@/features/camera/api";
import type { GuestSessionInfo } from "@/features/events/api";
import "./studio.css";
import Editor, { type EditorDraft } from "./Editor";
import { geometry, layouts, type Layout } from "./layout";

export default function Studio({
  code,
  guestSession,
  onPhotoSaved,
  onClose,
}: {
  code: string;
  guestSession?: GuestSessionInfo | null;
  onPhotoSaved?: (photo: PhotoItem) => void;
  onClose: () => void;
}) {
  const [layout, setLayout] = useState<Layout>("strip");
  const [photos, setPhotos] = useState<string[]>([]);
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [delay, setDelay] = useState(3);
  const [mirrored, setMirrored] = useState(true);
  const [remaining, setRemaining] = useState<number | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const counting = remaining !== null;
  const video = useRef<HTMLVideoElement>(null);
  const draft = useRef<EditorDraft | null>(null);
  const urls = useRef<string[]>([]);
  const count = geometry(layout).slots.length;
  const complete = photos.length >= count;
  useEffect(() => () => urls.current.forEach(url => URL.revokeObjectURL(url)), []);
  useEffect(() => () => window.clearInterval(timer.current), []);

  useEffect(() => {
    if (editing || complete) return;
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
  }, [editing, complete]);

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
    setDelay(duration);
    setError("");
    setRemaining(duration);
    timer.current = window.setInterval(() => {
      const seconds = Math.ceil((deadline - performance.now()) / 1000);
      if (seconds > 0) setRemaining(seconds);
      else {
        try {
          const photo = capture();
          if (!photo) return cancelCountdown();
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

  if (editing) return <main className="booth editor-page"><Editor layout={layout} photos={photos} code={code} guestSession={guestSession} onPhotoSaved={onPhotoSaved} draft={draft} onBack={() => setEditing(false)} /></main>;
  return <main className="booth">
    <header><button onClick={onClose}>← Phòng sự kiện</button><strong>SnapBooth · {code}</strong></header>
      <h1>Camera Studio</h1>
      <div className="studio-grid"><section className="worktop">
        {!complete ? <div className="camera-preview"><video ref={video} autoPlay playsInline muted onLoadedData={() => setReady(true)} className={mirrored ? "viewfinder mirrored" : "viewfinder"} />
          {counting && <output className="camera-countdown" aria-label="Số giây còn lại">{remaining}</output>}
        </div> :
          <img className="viewfinder review" src={photos[count - 1]} alt="Ảnh vừa chọn" />}
        {error && !complete && <p role="status">{error}</p>}
        {!complete && <div className="camera-settings">
          <div className="choices" role="group" aria-label="Chọn thời gian để chụp liên tiếp"><Timer size={17}/> Chụp liên tiếp
            {[3, 5, 10].map(seconds => <button key={seconds} disabled={!ready || counting} onClick={() => startCountdown(seconds, count - photos.length)}>{seconds} giây</button>)}
          </div>
          <button className="mirror-toggle" disabled={counting} aria-pressed={mirrored} onClick={() => setMirrored(!mirrored)}><FlipHorizontal2 size={17}/> Lật gương</button>
        </div>}
        {!complete && <div className="choices"><button className="primary" disabled={!ready} onClick={counting ? cancelCountdown : () => startCountdown(delay, 1)}><Camera size={17}/> {counting ? "Dừng chụp" : "Chụp 1 ảnh"}</button>
          <label className="upload"><Images size={17}/> Chọn ảnh từ máy<input type="file" disabled={counting} accept="image/jpeg,image/png,image/webp" multiple onChange={e => {
            const files = Array.from(e.target.files ?? []).slice(0, count - photos.length);
            const added = files.map(file => URL.createObjectURL(file));
            urls.current.push(...added);
            setPhotos([...photos, ...added]);
            e.target.value = "";
          }}/></label></div>}
      </section><aside><h2>Bố cục ảnh</h2><div className="choices">
        {(Object.keys(layouts) as Layout[]).map(key => <button key={key} disabled={counting} aria-pressed={key === layout} onClick={() => setLayout(key)}>{layouts[key].name}</button>)}
      </div><h2>Ảnh đã chọn · {Math.min(count, photos.length)}/{count}</h2>
      <div className="strip-preview" style={{ gridTemplateColumns: "repeat(" + layouts[layout].cols + ", 1fr)" }}>
        {geometry(layout).slots.map((_, i) => photos[i] ? <button key={i} disabled={counting} aria-label={"Bỏ ảnh " + (i + 1)} onClick={() => setPhotos(photos.filter((__, j) => j !== i))}><img src={photos[i]} alt={"Ảnh " + (i + 1)} /></button> : <span key={i}>{i + 1}</span>)}
      </div><button className="primary" disabled={!complete} onClick={() => setEditing(true)}>Tiếp tục trang trí →</button></aside></div>
  </main>;
}
