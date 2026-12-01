import { lazy, Suspense, useState } from "react";
import { ArrowRight, Camera, Heart, Images, LockKeyhole, QrCode } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Photo } from "@/components/Photo";

const photos = [1, 2, 3, 4, 1, 3];
const Studio = lazy(() => import("../studio/Studio"));

export default function EventPage() {
  const { code = "EVENT" } = useParams();
  const [nickname, setNickname] = useState("");
  const [started, setStarted] = useState(false);
  if (started) return <Suspense fallback={<p className="p-8">Đang mở studio…</p>}>
    <Studio code={code} onClose={() => setStarted(false)} />
  </Suspense>;

  return (
    <div className="min-h-screen bg-cream">
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Link to="/" className="text-lg font-extrabold text-plum">Snap<span className="text-brand">Booth</span></Link>
          <span className="rounded-full bg-blush px-3 py-1 text-[11px] font-extrabold tracking-widest text-brand">{code}</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <div className="grid gap-8 lg:grid-cols-[1fr_0.85fr] lg:items-start">
          <section>
            <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Bạn được mời tham gia</p>
            <h1 className="mt-3 text-4xl font-extrabold tracking-tight md:text-5xl">Sinh nhật của Linh</h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-plum/70">
              Cùng mọi người chụp những tấm ảnh thật vui và góp chúng vào album chung của sự kiện.
            </p>
            <div className="mt-7 rounded-3xl bg-blush p-5">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-white text-brand"><Camera className="size-5" /></span>
                <div><p className="text-sm font-extrabold">Sẵn sàng tạo dáng?</p><p className="text-xs text-plum/60">Chọn biệt danh trước khi bắt đầu.</p></div>
              </div>
              <label htmlFor="nickname" className="mt-5 block text-xs font-extrabold">Biệt danh của bạn</label>
              <input id="nickname" value={nickname} onChange={(event) => setNickname(event.target.value)} placeholder="Ví dụ: Minh vui vẻ" className="mt-2 h-11 w-full rounded-xl border border-black/10 bg-white px-3.5 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/20" />
              <button type="button" onClick={() => setStarted(true)} disabled={!nickname.trim()} className="mt-3 inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-brand text-sm font-bold text-white hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50">
                {started ? "Đã sẵn sàng" : "Bắt đầu chụp"} <ArrowRight className="size-4" />
              </button>
            </div>
          </section>
          <section className="rounded-3xl bg-plum p-5 text-white">
            <div className="flex items-center justify-between">
              <p className="flex items-center gap-2 text-sm font-extrabold"><Images className="size-4" /> Album chung</p>
              <span className="flex items-center gap-1 text-[11px] text-white/60"><span className="size-1.5 rounded-full bg-emerald-400" /> Trực tiếp</span>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-2">
              {photos.map((photo, index) => <Photo key={`${photo}-${index}`} src={`/landing/p${photo}.jpg`} className="aspect-square rounded-xl" />)}
            </div>
            <div className="mt-5 flex items-center justify-between text-xs text-white/70">
              <span className="flex items-center gap-1.5"><Heart className="size-3.5" /> 6 khoảnh khắc</span>
              <span className="flex items-center gap-1.5"><LockKeyhole className="size-3.5" /> Chỉ người trong sự kiện</span>
            </div>
            <div className="mt-6 rounded-2xl bg-white/10 p-4 text-center">
              <QrCode className="mx-auto size-16" />
              <p className="mt-2 text-[11px] text-white/70">Mời thêm bạn bằng mã {code}</p>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
