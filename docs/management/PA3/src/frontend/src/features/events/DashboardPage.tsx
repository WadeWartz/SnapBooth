import { CalendarDays, ChevronRight, Images, LogOut, Plus, QrCode, Settings2, Users } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Logo } from "@/components/Logo";
import { useAuthStore } from "@/stores/authStore";

const events = [
  { name: "Sinh nhật của Linh", code: "LINH26", date: "12 tháng 6, 2026", photos: 24, guests: 18, status: "Đang hoạt động" },
  { name: "Tiệc cuối năm lớp 12A", code: "12A2026", date: "28 tháng 5, 2026", photos: 86, guests: 42, status: "Đã lưu trữ" },
];

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const navigate = useNavigate();

  const signOut = () => {
    logout();
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-cream">
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Logo />
          <div className="flex items-center gap-4">
            <span className="hidden text-right sm:block"><span className="block text-xs font-extrabold">{user?.fullName ?? "Chủ sự kiện"}</span><span className="block text-[11px] text-plum/50">{user?.email}</span></span>
            <button type="button" onClick={signOut} aria-label="Đăng xuất" className="rounded-full p-2 text-plum/60 hover:bg-blush hover:text-brand"><LogOut className="size-4" /></button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div><p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Khu vực chủ sự kiện</p><h1 className="mt-2 text-3xl font-extrabold tracking-tight">Những cuộc vui của bạn</h1><p className="mt-2 text-sm text-plum/70">Tạo sự kiện, chia sẻ mã và quản lý album chung.</p></div>
          <button type="button" className="inline-flex items-center justify-center gap-2 rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white hover:bg-brand-dark"><Plus className="size-4" /> Tạo sự kiện mới</button>
        </div>
        <div className="mt-8 grid gap-5 md:grid-cols-2">
          {events.map((event) => (
            <article key={event.code} className="rounded-3xl bg-white p-5 shadow-sm ring-1 ring-black/5">
              <div className="flex items-start justify-between gap-4"><div><span className="rounded-full bg-blush px-3 py-1 text-[10px] font-extrabold text-brand">{event.status}</span><h2 className="mt-3 text-xl font-extrabold">{event.name}</h2><p className="mt-1 flex items-center gap-1.5 text-xs text-plum/60"><CalendarDays className="size-3.5" /> {event.date}</p></div><span className="rounded-xl bg-lilac p-3 text-brand"><QrCode className="size-5" /></span></div>
              <div className="mt-5 grid grid-cols-3 gap-2 border-y border-black/5 py-4 text-xs"><span className="flex items-center gap-1.5"><Images className="size-3.5 text-brand" /> {event.photos} ảnh</span><span className="flex items-center gap-1.5"><Users className="size-3.5 text-brand" /> {event.guests} khách</span><span className="flex items-center gap-1.5"><Settings2 className="size-3.5 text-brand" /> {event.code}</span></div>
              <div className="mt-4 flex gap-2"><Link to={`/e/${event.code}`} className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-full bg-brand px-4 py-2 text-xs font-bold text-white hover:bg-brand-dark">Mở sự kiện <ChevronRight className="size-3.5" /></Link><button type="button" className="rounded-full border border-brand/30 px-4 py-2 text-xs font-bold text-brand hover:bg-blush">Quản lý</button></div>
            </article>
          ))}
        </div>
      </main>
    </div>
  );
}
