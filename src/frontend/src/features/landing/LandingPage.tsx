import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlignJustify, ArrowUpRight, Check, Download, Globe, Heart, LayoutGrid, Lock, LogOut, Plus,
  QrCode, Rows3, ScanLine, ShieldCheck, Smile, Sparkles, Square, Timer, Tv, Wand2, Images,
} from "lucide-react";
import { Logo } from "@/components/Logo";
import { Photo } from "@/components/Photo";
import { useAuthStore } from "@/stores/authStore";

/* Ảnh đặt trong public/landing/ (p1-p4.jpg, c1-c4.jpg). Thiếu ảnh thì hiện nền hồng. */
const P = [1, 2, 3, 4].map((n) => `/landing/p${n}.jpg`);
const C = [1, 2, 3, 4].map((n) => `/landing/c${n}.jpg`);

const btn = "inline-flex items-center justify-center gap-1.5 rounded-full px-5 py-2.5 text-sm font-bold transition-colors";
const btnPrimary = `${btn} bg-brand text-white hover:bg-brand-dark`;
const btnOutline = `${btn} border border-brand/30 bg-white text-brand hover:bg-blush`;
const card = "rounded-3xl bg-white ring-1 ring-black/5 shadow-sm";

function Heading({ eyebrow, title, children, center }: { eyebrow: string; title: ReactNode; children?: ReactNode; center?: boolean }) {
  return (
    <div className={center ? "mx-auto max-w-2xl text-center" : ""}>
      <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">{eyebrow}</p>
      <h2 className="mt-3 text-3xl font-extrabold leading-tight tracking-tight md:text-4xl">{title}</h2>
      {children && <p className="mt-3 text-sm leading-relaxed text-plum/70">{children}</p>}
    </div>
  );
}

function Section({ id, tone = "", children }: { id?: string; tone?: string; children: ReactNode }) {
  return (
    <section id={id} className={`scroll-mt-16 ${tone}`}>
      <div className="mx-auto max-w-6xl px-5 py-16 md:py-20">{children}</div>
    </section>
  );
}

/* ---------- Header ---------- */
function Header() {
  const user = useAuthStore((s) => s.user);
  const token = useAuthStore((s) => s.token);
  const logout = useAuthStore((s) => s.logout);
  const isAuthenticated = Boolean(token && user);
  const links = [["#how", "Cách hoạt động"], ["#studio", "Góc sáng tạo"], ["#faq", "Câu hỏi thường gặp"]];
  return (
    <header className="sticky top-0 z-30 border-b border-black/5 bg-cream/90 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-5">
        <Logo />
        <nav className="hidden gap-7 text-xs font-bold text-plum/70 md:flex">
          {links.map(([href, label]) => (
            <a key={href} href={href} className="hover:text-brand">{label}</a>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <>
              <span className="hidden text-xs font-bold text-plum/80 sm:inline">{user?.fullName}</span>
              {user?.role === "admin" && (
                <Link to="/admin" className={`${btnOutline} !py-2 text-xs`}>
                  <ShieldCheck className="size-3.5" /> Quản trị Admin
                </Link>
              )}
              <Link to="/dashboard" className={`${btnPrimary} !py-2 text-xs`}>Quản lý sự kiện <ArrowUpRight className="size-3.5" /></Link>
              <button
                type="button"
                onClick={() => logout()}
                aria-label="Đăng xuất"
                title="Đăng xuất"
                className="rounded-full p-2 text-plum/60 transition-colors hover:bg-blush hover:text-brand"
              >
                <LogOut className="size-4" />
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="text-xs font-bold text-plum/70 hover:text-brand">Đăng nhập</Link>
              <Link to="/register" className={`${btnPrimary} !py-2 text-xs`}>Tạo sự kiện <ArrowUpRight className="size-3.5" /></Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

/* ---------- Hero ---------- */
function JoinForm() {
  const [code, setCode] = useState("");
  const navigate = useNavigate();
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const c = code.replace(/\s+/g, "").toUpperCase();
    if (c) navigate(`/e/${encodeURIComponent(c)}`);
  };
  return (
    <form id="join" onSubmit={submit} className={`${card} mt-8 flex max-w-md items-center gap-3 p-2 pl-4 focus-within:ring-2 focus-within:ring-brand`}>
      <QrCode className="size-5 shrink-0 text-brand" />
      <label className="flex-1">
        <span className="block text-[11px] font-bold">Bạn đã có mã sự kiện?</span>
        <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="Nhập mã của bạn"
          className="w-full bg-transparent text-sm uppercase outline-none placeholder:normal-case placeholder:text-plum/40" />
      </label>
      <button className="rounded-xl bg-brand px-4 py-2 text-sm font-bold text-white hover:bg-brand-dark">Tham gia</button>
    </form>
  );
}

function Polaroid({ src, caption, className = "" }: { src: string; caption?: string; className?: string }) {
  return (
    <div className={`bg-white p-2.5 pb-3 shadow-xl ring-1 ring-black/5 ${className}`}>
      <Photo src={src} className="aspect-[4/5] w-full" />
      {caption && <p className="mt-2 text-center text-xs font-extrabold text-brand">{caption}</p>}
    </div>
  );
}

function Hero() {
  const token = useAuthStore((s) => s.token);
  return (
    <section className="mx-auto grid max-w-6xl items-center gap-12 px-5 pb-16 pt-12 md:grid-cols-2 md:pt-20">
      <div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-blush px-3 py-1 text-xs font-bold text-brand">
          <Sparkles className="size-3.5" /> Photobooth online cho mọi cuộc vui
        </span>
        <h1 className="mt-5 text-5xl font-extrabold leading-[1.05] tracking-tight md:text-6xl">
          Chụp một tấm.<br />Giữ cả niềm vui.
        </h1>
        <p className="mt-5 max-w-md text-sm leading-relaxed text-plum/70">
          Biến điện thoại hay máy tính thành photobooth cho buổi tiệc. Cùng tạo dáng, thêm chút sáng tạo và gom mọi khoảnh khắc vào một album chung.
        </p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Link to={token ? "/dashboard" : "/register"} className={btnPrimary}>Tạo sự kiện <ArrowUpRight className="size-4" /></Link>
          <a href="#join" className={btnOutline}>Tham gia bằng mã <QrCode className="size-4" /></a>
        </div>
        <p className="mt-5 flex items-center gap-1.5 text-xs text-plum/60">
          <Check className="size-3.5 text-brand" /> Khách không cần tài khoản. Không cần cài ứng dụng.
        </p>
        <JoinForm />
      </div>

      <div className="relative mx-auto h-[420px] w-full max-w-md" aria-hidden>
        <div className="absolute left-2 top-10 w-32 -rotate-6 space-y-2 bg-white p-2.5 shadow-xl ring-1 ring-black/5">
          {[0, 1, 2].map((i) => <Photo key={i} src={P[i]} className="aspect-[4/3]" />)}
          <p className="text-center text-[10px] font-extrabold text-brand">mình bên nhau ♡</p>
        </div>
        <Polaroid src={P[3]} caption="hôm nay vui quá! ♡" className="absolute right-2 top-0 w-56 rotate-3" />
        <div className={`${card} absolute bottom-4 right-0 flex items-center gap-3 p-3 -rotate-2`}>
          <span className="grid size-9 place-items-center rounded-xl bg-mint text-brand"><Images className="size-4" /></span>
          <div>
            <p className="text-xs font-extrabold">Album của chúng mình</p>
            <p className="text-[11px] text-plum/60">Mọi người cùng thêm ảnh</p>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------- Dải tính năng ---------- */
function Perks() {
  const items = [
    [ScanLine, "Quét mã là vào", "Mỗi người một mã sự kiện riêng."],
    [Wand2, "AI cũng có một góc vui", "Gợi ý khung và sticker hợp tiệc."],
    [Images, "Ảnh về chung một chỗ", "Không cần ai gửi lại từng tấm."],
  ] as const;
  return (
    <div className="bg-blush">
      <div className="mx-auto grid max-w-6xl gap-5 px-5 py-6 md:grid-cols-3">
        {items.map(([Icon, title, sub]) => (
          <div key={title} className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-full bg-white text-brand"><Icon className="size-5" /></span>
            <div>
              <p className="text-sm font-extrabold">{title}</p>
              <p className="text-xs text-plum/60">{sub}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- Ba bước ---------- */
function Steps() {
  const steps = [
    { bg: "bg-lilac", title: "Tạo một sự kiện", desc: "Đặt tên, chọn cách tham gia và chuẩn bị góc ảnh mang dấu ấn của bạn.",
      mock: (
        <div className="space-y-2">
          <p className="text-[11px] font-bold">Sự kiện của bạn</p>
          <div className="rounded-lg border border-black/10 px-2 py-1.5 text-xs">Sinh nhật của Linh</div>
          <div className="rounded-lg bg-brand py-1.5 text-center text-xs font-bold text-white">Tạo sự kiện</div>
        </div>) },
    { bg: "bg-blush", title: "Gửi lời mời bằng QR", desc: "Chia sẻ mã QR, đường dẫn hoặc mã sự kiện. Khách mở trình duyệt là có thể tham gia.",
      mock: (
        <div className="flex items-center gap-3">
          <QrCode className="size-14 text-plum" />
          <div>
            <p className="text-xs font-extrabold">Vào chụp cùng mình!</p>
            <p className="mt-1 text-sm font-extrabold tracking-widest text-brand">LINH26</p>
          </div>
        </div>) },
    { bg: "bg-mint", title: "Cùng chụp, cùng giữ", desc: "Mọi người chụp và trang trí ảnh. Bạn duyệt ảnh, xem album và tải về sau buổi tiệc.",
      mock: (
        <div>
          <p className="mb-2 flex items-center justify-between text-[11px] font-bold">Album của Linh <Heart className="size-3 text-brand" /></p>
          <div className="grid grid-cols-3 gap-1.5">{P.slice(0, 3).map((s) => <Photo key={s} src={s} className="aspect-square rounded-md" />)}</div>
        </div>) },
  ];
  return (
    <Section id="how">
      <Heading center eyebrow="Từ lời mời đến kỷ niệm" title="Một cuộc vui. Ba bước thật đơn giản.">
        Bạn lo ý tưởng buổi tiệc. SnapBooth lo góc ảnh để mọi người cùng góp vui.
      </Heading>
      <ol className="mt-12 grid gap-8 md:grid-cols-3">
        {steps.map((s, i) => (
          <li key={s.title}>
            <div className={`${s.bg} grid h-44 place-items-center rounded-3xl p-5`}>
              <div className="w-full max-w-[210px] rounded-2xl bg-white p-3 shadow-sm">{s.mock}</div>
            </div>
            <div className="mt-4 flex gap-3">
              <span className="text-xs font-extrabold text-brand">0{i + 1}</span>
              <div>
                <h3 className="font-extrabold">{s.title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-plum/70">{s.desc}</p>
              </div>
            </div>
          </li>
        ))}
      </ol>
    </Section>
  );
}

/* ---------- Góc sáng tạo (chọn layout + màu khung) ---------- */
const LAYOUTS = [
  { id: "single", label: "Ảnh đơn", icon: Square, cols: 1, count: 1, w: "w-56" },
  { id: "grid", label: "Lưới 2 × 2", icon: LayoutGrid, cols: 2, count: 4, w: "w-64" },
  { id: "strip4", label: "Dải 4 ảnh", icon: Rows3, cols: 1, count: 4, w: "w-32" },
  { id: "strip6", label: "Dải 6 ảnh", icon: AlignJustify, cols: 2, count: 6, w: "w-52" },
];
const FRAME_COLORS = ["#b3285a", "#f7c6d4", "#e4def5", "#d7e6d2", "#2d1e27"];

function Studio() {
  const [layout, setLayout] = useState(LAYOUTS[1]);
  const [color, setColor] = useState(FRAME_COLORS[0]);
  return (
    <Section id="studio" tone="bg-blush">
      <div className="grid gap-6 md:grid-cols-2 md:items-end">
        <Heading eyebrow="Mỗi tấm ảnh, một chút cá tính" title={<>Tạo dáng hết mình.<br />Trang trí đúng gu.</>} />
        <p className="text-sm leading-relaxed text-plum/70">
          Từ dải ảnh kiểu photobooth đến khung ảnh riêng cho buổi tiệc, mỗi góc nhỏ đều để ai cũng được là chính mình.
        </p>
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-5">
        <div className={`${card} grid gap-6 p-5 sm:grid-cols-2 lg:col-span-3`}>
          <div className="grid min-h-72 place-items-center rounded-2xl bg-blush/60 p-4">
            <div className={`${layout.w} p-2.5 pb-7 shadow-lg transition-all`} style={{ background: color }}>
              <div className="grid gap-1.5" style={{ gridTemplateColumns: `repeat(${layout.cols}, 1fr)` }}>
                {Array.from({ length: layout.count }, (_, i) => <Photo key={i} src={P[i % 4]} className="aspect-[4/3]" />)}
              </div>
              <p className="mt-2 text-center text-[10px] font-extrabold text-white mix-blend-difference">cử vui như hôm nay ♡</p>
            </div>
          </div>
          <div>
            <p className="text-sm font-extrabold">Chọn bố cục của bạn</p>
            <div className="mt-3 grid grid-cols-2 gap-2" role="radiogroup" aria-label="Bố cục">
              {LAYOUTS.map((l) => (
                <button key={l.id} role="radio" aria-checked={layout.id === l.id} onClick={() => setLayout(l)}
                  className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-bold transition-colors ${layout.id === l.id ? "border-brand bg-blush text-brand" : "border-black/10 hover:bg-blush/50"}`}>
                  <l.icon className="size-4" /> {l.label}
                </button>
              ))}
            </div>
            <p className="mt-5 text-sm font-extrabold">Một màu thật hợp tâm trạng</p>
            <div className="mt-3 flex gap-2.5" role="radiogroup" aria-label="Màu khung">
              {FRAME_COLORS.map((c) => (
                <button key={c} role="radio" aria-checked={color === c} aria-label={`Màu ${c}`} onClick={() => setColor(c)}
                  className={`size-8 rounded-full ring-offset-2 ${color === c ? "ring-2 ring-brand" : "ring-1 ring-black/10"}`} style={{ background: c }} />
              ))}
            </div>
            <div className="mt-6 flex items-center gap-4 text-xs font-bold text-plum/60">
              <span className="flex items-center gap-1"><Timer className="size-3.5" /> 3 giây</span>
              <span className="flex items-center gap-1"><Sparkles className="size-3.5" /> Chụp liên tiếp</span>
            </div>
          </div>
        </div>

        <div className="space-y-6 lg:col-span-2">
          {[
            [LayoutGrid, "Bố cục nào cũng xinh", "Ảnh đơn, lưới 2 × 2, dải 4 hoặc 6 ảnh. Đổi kiểu để kể câu chuyện theo cách riêng."],
            [Smile, "Cử tự nhiên trước ống kính", "Đếm ngược, lật gương và chụp lại. Thêm khung, nhãn dán, chữ hoặc nét vẽ tay cho bạn thích."],
          ].map(([Icon, title, desc]) => {
            const I = Icon as typeof Smile;
            return (
              <div key={title as string}>
                <I className="size-5 text-brand" />
                <h3 className="mt-2 font-extrabold">{title as string}</h3>
                <p className="mt-1 text-sm leading-relaxed text-plum/70">{desc as string}</p>
              </div>
            );
          })}
          <div className={`${card} p-4`}>
            <p className="flex items-center gap-1.5 text-sm font-extrabold"><Wand2 className="size-4 text-brand" /> Bí ý tưởng? Có AI gợi ý.</p>
            <p className="mt-1 text-xs leading-relaxed text-plum/70">Nhập chủ đề sự kiện để nhận gợi ý khung và nhãn dán hợp với phong cách buổi tiệc.</p>
          </div>
        </div>
      </div>
    </Section>
  );
}

/* ---------- Album + Live Wall ---------- */
function Album() {
  return (
    <Section>
      <div className="grid gap-6 md:grid-cols-2 md:items-end">
        <Heading eyebrow="Niềm vui không dừng ở lúc chụp" title={<>Mỗi người một góc nhìn.<br />Cùng giữ trong một album.</>} />
        <p className="text-sm leading-relaxed text-plum/70">Ảnh được tải lên album chung của sự kiện, để khoảnh khắc không lạc trong những cuộc trò chuyện.</p>
      </div>

      <div className="mt-10 grid gap-6 md:grid-cols-2">
        <div className={`${card} p-5`}>
          <div className="flex items-center justify-between">
            <p className="text-sm font-extrabold">Sinh nhật của Linh <Heart className="inline size-3 text-brand" /></p>
            <span className="inline-flex items-center gap-1 rounded-full bg-blush px-3 py-1 text-[11px] font-bold text-brand"><Download className="size-3" /> Tải ZIP</span>
          </div>
          <div className="mt-4 grid grid-cols-3 gap-2">
            {Array.from({ length: 6 }, (_, i) => <Photo key={i} src={P[i % 4]} className="aspect-[4/5] rounded-lg" />)}
          </div>
          <h3 className="mt-5 flex items-center gap-2 font-extrabold"><Images className="size-4 text-brand" /> Không còn “gửi ảnh cho mình với!”</h3>
          <p className="mt-1 text-sm leading-relaxed text-plum/70">Xem lại ảnh ở một nơi. Tải từng tấm yêu thích hoặc tải trọn album dạng ZIP để lưu giữ sau buổi tiệc.</p>
        </div>

        <div className="rounded-3xl bg-plum p-5 text-white">
          <div className="rounded-2xl bg-black/30 p-3">
            <div className="mb-2 flex items-center justify-between text-[11px] font-bold">
              <span>Sinh nhật của Linh</span>
              <span className="flex items-center gap-1.5 text-white/70"><span className="size-1.5 animate-pulse rounded-full bg-emerald-400" /> Đang chiếu trực tiếp</span>
            </div>
            <div className="grid grid-cols-3 gap-1.5">
              {Array.from({ length: 6 }, (_, i) => <Photo key={i} src={P[(i + 1) % 4]} className="aspect-[4/3] rounded-md" />)}
            </div>
            <p className="mt-2 text-center text-[10px] text-white/60">Quét mã sự kiện, góp thêm khoảnh khắc cho bàn tiệc</p>
          </div>
          <h3 className="mt-5 flex items-center gap-2 font-extrabold"><Tv className="size-4" /> Cả căn phòng cùng xem niềm vui.</h3>
          <p className="mt-1 text-sm leading-relaxed text-white/70">Trình chiếu ảnh mới theo thời gian thực trên TV hoặc máy chiếu. Với chế độ kiểm duyệt, ảnh được duyệt trước khi xuất hiện.</p>
        </div>
      </div>
    </Section>
  );
}

/* ---------- Dịp nào cũng có chuyện để nhớ ---------- */
function UseCases() {
  const items = [
    ["Đám cưới & lễ đính hôn", "Ngày chung đôi", "Giữ cả những góc ảnh đáng yêu của khách mời, không chỉ ảnh của nhiếp ảnh gia."],
    ["Sinh nhật & tiệc gia đình", "Thêm tuổi, thêm vui", "Một chiếc bánh, hội bạn thân và những tấm ảnh chẳng ai chịu dừng."],
    ["Kỷ yếu & lễ tốt nghiệp", "Thanh xuân trong khung", "Gom đủ những tụ tập trước khi mỗi người bắt đầu một hành trình mới."],
    ["Tiệc công ty & hội nhóm", "Đồng đội ngoài giờ", "Cất bớt vẻ nghiêm túc, thêm một góc cười cho buổi gặp gỡ vui hơn."],
  ];
  return (
    <Section>
      <Heading center eyebrow="Dịp nào cũng có chuyện để nhớ" title="Dành một góc cho những người bạn quý.">
        Từ buổi tiệc nhỏ đến ngày thật đặc biệt, niềm vui luôn đẹp hơn khi được sẻ chia.
      </Heading>
      <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {items.map(([tag, title, desc], i) => (
          <article key={title}>
            <Photo src={C[i]} className="aspect-[4/5] rounded-2xl" />
            <p className="mt-3 text-[10px] font-extrabold uppercase tracking-wider text-brand">{tag}</p>
            <h3 className="mt-1 font-extrabold">{title}</h3>
            <p className="mt-1 text-xs leading-relaxed text-plum/70">{desc}</p>
          </article>
        ))}
      </div>
    </Section>
  );
}

/* ---------- Chế độ sự kiện ---------- */
const MODES = [
  { id: "public", icon: Globe, title: "Công khai", desc: "Mỗi người đều xem được album và ảnh mới." },
  { id: "private", icon: Lock, title: "Riêng tư", desc: "Chỉ những người bạn mời mới truy cập." },
  { id: "moderated", icon: ShieldCheck, title: "Kiểm duyệt", desc: "Ảnh chỉ hiện sau khi chủ sự kiện duyệt." },
];

function Privacy() {
  const [mode, setMode] = useState("moderated");
  return (
    <Section tone="bg-blush">
      <div className="grid items-center gap-10 md:grid-cols-2">
        <div>
          <Heading eyebrow="Bạn là chủ cuộc vui" title={<>Cởi mở với niềm vui.<br />Chủ động với album.</>}>
            Chọn mọi người tham gia và cách ảnh xuất hiện. Một buổi tiệc của bạn, với những thiết lập phù hợp với bạn.
          </Heading>
          <p className="mt-5 flex items-start gap-2 text-xs text-plum/60">
            <Check className="mt-0.5 size-3.5 shrink-0 text-brand" /> Tài khoản chủ sự kiện giúp bạn quản lý, duyệt ảnh và tải album về sau buổi tiệc.
          </p>
        </div>
        <div className={`${card} p-5`}>
          <p className="text-sm font-extrabold">Chế độ sự kiện</p>
          <div className="mt-3 space-y-2" role="radiogroup" aria-label="Chế độ sự kiện">
            {MODES.map((m) => (
              <button key={m.id} role="radio" aria-checked={mode === m.id} onClick={() => setMode(m.id)}
                className={`flex w-full items-center gap-3 rounded-2xl border p-3 text-left transition-colors ${mode === m.id ? "border-brand bg-blush/60" : "border-black/10 hover:bg-blush/30"}`}>
                <m.icon className="size-5 shrink-0 text-brand" />
                <span className="flex-1">
                  <span className="block text-sm font-extrabold">{m.title}</span>
                  <span className="block text-xs text-plum/60">{m.desc}</span>
                </span>
                {mode === m.id && <Check className="size-4 text-brand" />}
              </button>
            ))}
          </div>
        </div>
      </div>
    </Section>
  );
}

/* ---------- FAQ ---------- */
function Faq() {
  const qa = [
    ["Khách mời có cần đăng ký tài khoản không?", "Không. Khách chỉ cần quét mã QR, mở đường dẫn hoặc nhập mã sự kiện. Tài khoản dành cho người tạo và quản lý sự kiện."],
    ["Có cần cài ứng dụng hay chuẩn bị máy ảnh không?", "Không cần cài ứng dụng. Bạn chỉ cần điện thoại hoặc máy tính có camera và cho phép trình duyệt truy cập camera để chụp ảnh."],
    ["Ảnh được lưu ở đâu và tải về thế nào?", "Ảnh được tải lên album chung của sự kiện. Bạn có thể tải từng ảnh, chủ sự kiện có thể tải trọn album dưới dạng tệp ZIP."],
    ["Làm sao để ảnh phù hợp mới hiện trên tường ảnh?", "Chọn chế độ Kiểm duyệt. Chủ sự kiện duyệt ảnh trước khi ảnh xuất hiện trong album và trên tường ảnh trực tiếp."],
  ];
  return (
    <Section id="faq">
      <div className="grid gap-10 md:grid-cols-3">
        <div>
          <Heading eyebrow="Trước khi bấm máy" title={<>Bạn hỏi nhỏ,<br />SnapBooth đáp ngay.</>}>
            Một vài điều đáng biết để cuộc vui bắt đầu nhẹ nhàng hơn.
          </Heading>
          <p className="mt-5 flex items-center gap-1.5 text-xs font-bold text-brand"><Heart className="size-3.5" /> Ít thao tác hơn. Nhiều khoảnh khắc hơn.</p>
        </div>
        <div className="divide-y divide-black/10 md:col-span-2">
          {qa.map(([q, a]) => (
            <details key={q} className="group py-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-extrabold [&::-webkit-details-marker]:hidden">
                {q} <Plus className="size-4 shrink-0 transition-transform group-open:rotate-45" />
              </summary>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-plum/70">{a}</p>
            </details>
          ))}
        </div>
      </div>
    </Section>
  );
}

/* ---------- CTA + Footer ---------- */
function Cta() {
  const token = useAuthStore((s) => s.token);
  return (
    <div className="mx-auto max-w-6xl px-5">
      <div className="relative overflow-hidden rounded-3xl bg-brand p-8 text-white md:p-12">
        <div className="relative z-10 max-w-md">
          <p className="text-[11px] font-extrabold uppercase tracking-widest text-white/70">Cuộc vui tiếp theo là của bạn</p>
          <h2 className="mt-3 text-3xl font-extrabold leading-tight md:text-4xl">Hẹn nhau trong một khung ảnh.</h2>
          <p className="mt-3 text-sm text-white/80">Tạo sự kiện, gửi mã và để những khoảnh khắc tự kể chuyện.</p>
          <div className="mt-6 flex flex-wrap items-center gap-4">
            <Link to={token ? "/dashboard" : "/register"} className={`${btn} bg-white text-brand hover:bg-blush`}>Tạo sự kiện <ArrowUpRight className="size-4" /></Link>
            <a href="#join" className="text-xs font-bold underline underline-offset-4">Có mã rồi? Tham gia ngay</a>
          </div>
          <p className="mt-6 text-[11px] text-white/60">Khách không cần tài khoản hay ứng dụng.</p>
        </div>
        <div className="absolute -right-4 top-6 hidden w-44 rotate-6 md:block" aria-hidden>
          <Polaroid src={P[0]} />
        </div>
      </div>
    </div>
  );
}

function Footer() {
  const cols = [
    ["Khám phá", [["#how", "Cách hoạt động"], ["#studio", "Góc sáng tạo"], ["#faq", "Câu hỏi thường gặp"]]],
    ["Cùng SnapBooth", [["/register", "Tạo sự kiện"], ["#join", "Tham gia bằng mã"], ["/login", "Đăng nhập / Đăng ký"]]],
  ] as const;
  return (
    <footer className="mx-auto mt-16 max-w-6xl px-5 pb-8">
      <div className="flex flex-col justify-between gap-8 md:flex-row">
        <div>
          <Logo />
          <p className="mt-3 max-w-xs text-xs leading-relaxed text-plum/60">Góc ảnh online cho mọi cuộc vui của bạn. Chụp cùng nhau, giữ cùng nhau.</p>
        </div>
        <div className="flex gap-16">
          {cols.map(([title, links]) => (
            <div key={title}>
              <p className="text-[11px] font-extrabold uppercase tracking-wider text-brand">{title}</p>
              <ul className="mt-3 space-y-2 text-xs text-plum/70">
                {links.map(([href, label]) => (
                  <li key={label}>{href.startsWith("/") ? <Link to={href} className="hover:text-brand">{label}</Link> : <a href={href} className="hover:text-brand">{label}</a>}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
      <div className="mt-10 flex justify-between border-t border-black/10 pt-4 text-[11px] text-plum/50">
        <span>© 2026 SnapBooth. Những khoảnh khắc thuộc về bạn.</span>
        <span>Làm đầy album, không làm đầy bộ nhớ.</span>
      </div>
    </footer>
  );
}

export default function LandingPage() {
  return (
    <>
      <Header />
      <main>
        <Hero />
        <Perks />
        <Steps />
        <Studio />
        <Album />
        <UseCases />
        <Privacy />
        <Faq />
        <Cta />
      </main>
      <Footer />
    </>
  );
}
