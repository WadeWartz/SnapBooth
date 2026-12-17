import { useEffect, useRef, useState, type RefObject } from "react";
import { Canvas, FabricImage, FabricObject, IText, filters, Canvas2dFilterBackend, setFilterBackend, util } from "fabric";
import { ArrowLeft, ArrowRight, Blend, Flower, Frame, Redo2, RotateCcw, Sparkles, Trash2, Type, Undo2 } from "lucide-react";
import { downloadImageDataUrl } from "@/lib/download";
import AssetPicker from "./AssetPicker";
import AlbumSaveDialog, { type SaveToAlbum } from "./AlbumSaveDialog";
import type { FrameOption, LayoutId } from "./api";
import { geometry, layouts, type Layout } from "./layout";
import "./editor.css";

const tools = ["Khung", "Sticker", "Chữ", "Bộ lọc", "Gợi ý AI"] as const;
const icons = [Frame, Flower, Type, Blend, Sparkles];
const labels = ["Khung", "Sticker", "Chữ", "Bộ lọc", "Gợi ý AI"];
const hints = ["Chọn một khung để xem trực tiếp trên dải ảnh.", "Chạm vào sticker để thêm vào dải ảnh. Bạn có thể chọn, di chuyển hoặc xoay sticker trên canvas.", "Nhập lời nhắn rồi kéo chữ đến vị trí bạn muốn.", "Chọn bộ lọc để đổi tông màu cho các bức ảnh.", "Mô tả chủ đề để tìm sticker cho dải ảnh."];
const presets = {
  "Gốc": () => [],
  Vintage: () => [new filters.Vintage()],
  "B&W": () => [new filters.Grayscale()],
  Warm: () => [new filters.BlendColor({ color: "#ffac55", mode: "tint", alpha: 0.18 })],
  Pastel: () => [new filters.Saturation({ saturation: -0.2 }), new filters.BlendColor({ color: "#ffe6ef", mode: "tint", alpha: 0.22 })],
};
setFilterBackend(new Canvas2dFilterBackend());

type Snapshot = { objects: ReturnType<FabricObject["toObject"]>[]; frame: string; filter: keyof typeof presets };
export type EditorDraft = { layout: Layout; photos: string[]; snapshot: Snapshot };
interface EditorProps {
  layout: Layout;
  layoutId: LayoutId;
  photos: string[];
  code: string;
  uploaderName: string;
  initialFrame?: FrameOption | null;
  onSaveToAlbum?: SaveToAlbum;
  draft: RefObject<EditorDraft | null>;
  onBack: () => void;
}

export default function Editor({ layout, layoutId, photos, code, uploaderName, initialFrame, onSaveToAlbum, draft, onBack }: EditorProps) {
  const [albumPreview, setAlbumPreview] = useState("");
  const mount = useRef<HTMLDivElement>(null);
  const canvas = useRef<Canvas | null>(null);
  const originals = useRef<FabricImage[]>([]);
  const frame = useRef<FabricImage | null>(null);
  const loadingAsset = useRef(false);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [tab, setTab] = useState<typeof tools[number]>("Sticker");
  const [frameName, setFrameName] = useState("");
  const [count, setCount] = useState(0);
  const [selected, setSelected] = useState(false);
  const [caption, setCaption] = useState("");
  const [color, setColor] = useState("#381f30");
  const [font, setFont] = useState("sans-serif");
  const [preset, setPreset] = useState<keyof typeof presets>("Gốc");
  const history = useRef<Snapshot[]>([]);
  const [cursor, setCursor] = useState(0);
  const metadata = useRef({ frame: "", filter: "Gốc" as keyof typeof presets });
  const [zoom, setZoom] = useState(100);
  const zoomValue = useRef(100);
  const resizeCanvas = useRef<() => void>(() => {});
  const empty: Snapshot = { objects: [], frame: "", filter: "Gốc" };
  function remember() {
    const scene = canvas.current;
    if (!scene) return;
    const snapshot = { ...metadata.current, objects: scene.getObjects().slice(originals.current.length).map(obj => obj.toObject()) };
    const current = draft.current?.snapshot;
    const index = current ? history.current.indexOf(current) : -1;
    history.current = [...history.current.slice(0, index + 1), snapshot].slice(-50);
    draft.current = { photos, layout, snapshot };
    setCursor(history.current.length - 1);
  }
  function applyFilter(key: keyof typeof presets) {
    originals.current.forEach(photo => { photo.filters = presets[key](); photo.applyFilters(); });
    metadata.current.filter = key;
    setPreset(key);
  }
  async function restore(snapshot: Snapshot, newEdit = false) {
    const scene = canvas.current;
    if (!scene) return;
    setBusy(true);
    try {
      const objects = await util.enlivenObjects<FabricObject>(snapshot.objects);
      if (canvas.current !== scene) return;
      scene.discardActiveObject();
      scene.remove(...scene.getObjects().slice(originals.current.length));
      scene.add(...objects);
      frame.current = snapshot.frame ? objects[0] as FabricImage : null;
      if (frame.current) frame.current.set({ selectable: false, evented: false });
      metadata.current.frame = snapshot.frame;
      setFrameName(snapshot.frame);
      setCount(objects.filter(o => o instanceof FabricImage && o !== frame.current).length);
      applyFilter(snapshot.filter);
      scene.requestRenderAll();
      if (newEdit) remember();
      else {
        draft.current = { photos, layout, snapshot };
        setCursor(history.current.indexOf(snapshot));
      }
    } catch { setError("Không thể khôi phục thiết kế. Hãy kiểm tra kết nối ảnh."); }
    finally { setBusy(false); }
  }

  useEffect(() => {
    const host = mount.current!;
    const element = document.createElement("canvas");
    host.appendChild(element);
    const { width, height, slots } = geometry(layout);
    const scene = new Canvas(element, { width, height, backgroundColor: "#fffaf4", selection: false, selectionKey: null, preserveObjectStacking: true });
    canvas.current = scene;
    function resize() {
      const zoom = Math.min((host.clientWidth - 32) / width, (host.clientHeight - 44) / height) * zoomValue.current / 100;
      scene.setDimensions({ width: Math.round(width * zoom), height: Math.round(height * zoom) });
      scene.setZoom(zoom);
    }
    resize();
    resizeCanvas.current = resize;
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    scene.on("selection:created", () => setSelected(true));
    scene.on("selection:updated", () => setSelected(true));
    scene.on("selection:cleared", () => setSelected(false));
    scene.on("object:modified", remember);
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Delete" && event.key !== "Backspace") return;
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)) return;
      const active = scene.getActiveObject();
      if (!active || (active instanceof IText && active.isEditing)) return;
      event.preventDefault();
      scene.discardActiveObject();
      scene.remove(active);
      if (active instanceof FabricImage) setCount(n => Math.max(0, n - 1));
      setSelected(false);
      setError("");
      remember();
    }
    window.addEventListener("keydown", onKeyDown);
    const controller = new AbortController();
    Promise.all(slots.map(async (slot, index) => {
      const image = await FabricImage.fromURL(photos[index], { crossOrigin: "anonymous", signal: controller.signal });
      const scale = Math.max(slot.width / image.width, slot.height / image.height);
      const w = slot.width / scale, h = slot.height / scale;
      image.set({ left: slot.left, top: slot.top, originX: "left", originY: "top", cropX: (image.width - w) / 2,
        cropY: (image.height - h) / 2, width: w, height: h, scaleX: scale, scaleY: scale, selectable: false, evented: false });
      return image;
    })).then(images => {
      if (controller.signal.aborted) return;
      originals.current = images;
      scene.add(...images);
      const saved = draft.current;
      history.current = [empty];
      if (saved?.photos === photos && saved.layout === layout) {
        history.current.push(saved.snapshot);
        void restore(saved.snapshot);
      } else {
        draft.current = { photos, layout, snapshot: empty };
        setReady(true);
        if (initialFrame) void addAsset(initialFrame.file_url, initialFrame.name, true);
      }
    }).catch(() => { if (!controller.signal.aborted) setError("Không đọc được ảnh. Quay lại studio để chọn ảnh khác."); });
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      controller.abort();
      observer.disconnect();
      canvas.current = null;
      scene.wrapperEl.remove();
      void scene.dispose();
    };
  }, [initialFrame, layout, photos]);

  async function addAsset(url: string, name: string, isFrame: boolean) {
    const scene = canvas.current;
    if (!scene || loadingAsset.current || (!isFrame && count >= 20)) return;
    loadingAsset.current = true;
    setBusy(true);
    setError("");
    try {
      const image = await FabricImage.fromURL(url, { crossOrigin: "anonymous" });
      if (canvas.current !== scene) return;
      const { width, height } = geometry(layout);
      if (isFrame) {
        image.set({ left: 0, top: 0, originX: "left", originY: "top", scaleX: width / image.width, scaleY: height / image.height, selectable: false, evented: false });
        if (frame.current) scene.remove(frame.current);
        frame.current = image;
        scene.insertAt(originals.current.length, image);
        setFrameName(name);
        metadata.current.frame = name;
      } else {
        image.scale(Math.min(width * 0.3 / image.width, height * 0.3 / image.height));
        image.set({ left: width / 2, top: height / 2, originX: "center", originY: "center" });
        scene.add(image);
        scene.setActiveObject(image);
        setCount(n => n + 1);
      }
      scene.requestRenderAll();
      remember();
    } catch { setError("Không tải được ảnh. Kiểm tra đường dẫn hoặc quyền CORS của tài nguyên."); }
    finally { loadingAsset.current = false; setBusy(false); }
  }
  function addText() {
    const scene = canvas.current;
    if (!scene || !caption.trim()) return;
    const { width, height } = geometry(layout);
    const text = new IText(caption.trim(), { left: width / 2, top: height / 2, originX: "center", originY: "center", fontSize: 32, fill: color, fontFamily: font });
    text.scale(Math.min(1, width * 0.9 / text.width));
    scene.add(text);
    scene.setActiveObject(text);
    scene.requestRenderAll();
    setCaption("");
    remember();
  }
  function removeSelected() {
    const scene = canvas.current;
    const active = scene?.getActiveObject();
    if (!scene || !active) return;
    scene.discardActiveObject();
    scene.remove(active);
    if (active instanceof FabricImage) setCount(n => Math.max(0, n - 1));
    setSelected(false);
    setError("");
    remember();
  }
  async function exportPhoto(destination: "album" | "download") {
    const scene = canvas.current;
    if (!scene) return;
    const viewport = scene.viewportTransform;
    try {
      scene.discardActiveObject();
      scene.requestRenderAll();
      const size = geometry(layout);
      scene.setViewportTransform([1, 0, 0, 1, 0, 0]);
      const imageData = scene.toDataURL({ format: "png", multiplier: 2, width: size.width, height: size.height });
      setError("");
      if (destination === "album") setAlbumPreview(imageData);
      else {
        const result = await downloadImageDataUrl(imageData, "SnapBooth-" + code + ".png");
        if (result === "opened") {
          setError("Trên iOS, hãy nhấn giữ vào ảnh vừa mở và chọn 'Lưu vào Ảnh'.");
        }
      }
    } catch { setError("Xuất PNG thất bại. Kiểm tra quyền truy cập ảnh rồi thử lại."); }
    finally { scene.setViewportTransform(viewport); scene.requestRenderAll(); }
  }
  const toolIndex = tools.indexOf(tab);
  return <div className="editor-shell"><div className="editor-intro"><div><small>CREATE YOUR MOMENT</small>
    <h1>Trang trí dải ảnh của bạn</h1><p>Thêm khung, sticker và những dòng chữ để lưu giữ khoảnh khắc thật đặc biệt.</p></div>
    <span className="event-pill"><i/> Sự kiện {code}</span></div>
    <div className="editor-grid"><nav className="edit-tools" aria-label="Công cụ chỉnh sửa"><h2>Công cụ chỉnh sửa</h2>
    {tools.map((tool,i) => { const Icon = icons[i]; return <button key={tool} aria-label={tool} aria-pressed={tab === tool} onClick={() => { setTab(tool); setError(""); }}><Icon size={19}/>{labels[i]}</button>; })}
    <div className="edit-hint"><strong>Gợi ý nhỏ ✨</strong><p>{hints[toolIndex]}</p></div>
    <button className="back-tool" onClick={onBack}><ArrowLeft size={14}/> Camera Studio</button></nav>
    <section className="preview-panel"><div className="preview-bar"><h2>Canvas Preview <span>· {layouts[layout].name}</span></h2><div className="flex items-center gap-2">
    {selected && <button type="button" disabled={busy} onClick={removeSelected} className="inline-flex items-center gap-1 rounded-full bg-red-600 px-3 py-1 text-xs font-bold text-white hover:bg-red-700"><Trash2 size={14}/> Xóa sticker</button>}
    <select aria-label="Thu phóng canvas" value={zoom} onChange={e => { zoomValue.current = Number(e.target.value); setZoom(zoomValue.current); resizeCanvas.current(); }}>
    {[50,75,100,125,150].map(n => <option key={n} value={n}>{n}%</option>)}</select></div></div>
    <div ref={mount} className="paper-stage" aria-label="Bản xem trước ảnh" inert={busy} />
    {!ready && !error && <p role="status">Đang dựng ảnh…</p>}</section>
    <aside className="library-panel"><fieldset disabled={!ready || busy}><legend>{["Frame Library","Sticker Library","Chú thích ảnh","Bộ lọc màu","AI Concept Advisor"][toolIndex]}</legend>
      {(tab === "Khung" || tab === "Sticker" || tab === "Gợi ý AI") && <AssetPicker key={tab} advisor={tab === "Gợi ý AI"} onManual={() => setTab("Sticker")} type={tab === "Khung" ? "frame" : "sticker"} preferredLayout={layoutId === "2x2" ? "2x2" : layoutId === "1x4" ? "1x4" : "1x1"} eventCode={code} disabled={tab !== "Khung" && count >= 20}
        onPick={asset => void addAsset(asset.file_url, asset.name, tab === "Khung" || asset.type === "frame")} />}
      {tab === "Khung" && frameName && <button onClick={() => { if (frame.current) canvas.current?.remove(frame.current); frame.current = null; metadata.current.frame = ""; setFrameName(""); remember(); }}>Bỏ khung · {frameName}</button>}
      {tab === "Chữ" && <><label>Nội dung<input value={caption} maxLength={160} onChange={e => setCaption(e.target.value)} /></label>
        <label>Phông chữ<select value={font} onChange={e => setFont(e.target.value)}><option value="sans-serif">Sans serif</option><option value="serif">Serif</option><option value="monospace">Monospace</option></select></label>
        <label>Màu chữ<input type="color" value={color} onChange={e => setColor(e.target.value)} /></label><button disabled={!caption.trim()} onClick={addText}>Thêm chữ</button></>}
      {tab === "Bộ lọc" && <div className="choices">{(Object.keys(presets) as (keyof typeof presets)[]).map(key => <button key={key} aria-pressed={preset === key} onClick={() => {
        setError("");
        applyFilter(key);
        canvas.current?.requestRenderAll();
        remember();
      }}>{key}</button>)}</div>}
    </fieldset>
    {tab === "Sticker" && <small>Sticker · {count}/20</small>}
    {selected && <button disabled={busy} onClick={removeSelected}>Xóa mục đang chọn</button>}
    {error && <p role="alert">{error}</p>}
    </aside></div><footer className="edit-footer"><div className="history-tools">
    <button disabled={busy || cursor <= 0} onClick={() => void restore(history.current[cursor-1])}><Undo2/> Hoàn tác</button>
    <button disabled={busy || cursor >= history.current.length-1} onClick={() => void restore(history.current[cursor+1])}><Redo2/> Làm lại</button>
    <button disabled={busy || !ready || (!count && !frameName && preset === "Gốc" && !canvas.current?.getObjects().some(o=>o instanceof IText))} onClick={() => void restore(empty, true)}><RotateCcw/> Đặt lại</button></div>
    <small><Sparkles size={12}/> Giữ bản chỉnh sửa trong phiên studio</small>
    <button disabled={!ready || busy} onClick={() => void exportPhoto("download")}>Xuất PNG</button>
    <button className="primary" disabled={!ready || busy} onClick={() => void exportPhoto("album")}>Lưu vào album <ArrowRight size={15}/></button></footer>
    {albumPreview && <AlbumSaveDialog photo={{ imageData: albumPreview, layout: layoutId, eventCode: code, uploaderName }}
      onSave={onSaveToAlbum} onClose={() => setAlbumPreview("")} />}
    </div>;
}
