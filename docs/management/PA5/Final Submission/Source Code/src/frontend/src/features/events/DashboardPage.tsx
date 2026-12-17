import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, ChevronRight, Images, LogOut, Plus, QrCode, Settings2, Users } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Logo } from "@/components/Logo";
import { Button, buttonVariants } from "@/components/ui/button";
import { getErrorMessage } from "@/features/auth/api";
import { useAuthStore } from "@/stores/authStore";
import { listEvents, statusLabels, type DashboardEvent } from "./api";
import EventInvitation from "./EventInvitation";
import CreateEventForm from "./CreateEventForm";

function EventCard({ event }: { event: DashboardEvent }) {
  return (
            <article  className="rounded-3xl bg-white p-5 shadow-sm ring-1 ring-black/5">
              <div className="flex items-start justify-between gap-4"><div><span className="rounded-full bg-blush px-3 py-1 text-[10px] font-extrabold text-brand">{statusLabels[event.status]}</span><h2 className="mt-3 text-xl font-extrabold">{event.title}</h2><p className="mt-1 flex items-center gap-1.5 text-xs text-plum/60"><CalendarDays className="size-3.5" /> {new Date(event.created_at).toLocaleDateString("vi-VN")}</p></div><span className="rounded-xl bg-lilac p-3 text-brand"><QrCode className="size-5" /></span></div>
              <div className="mt-5 grid grid-cols-3 gap-2 border-y border-black/5 py-4 text-xs"><span className="flex items-center gap-1.5"><Images className="size-3.5 text-brand" /> {event.photo_count} ảnh</span><span className="flex items-center gap-1.5"><Users className="size-3.5 text-brand" /> {event.guest_count} khách</span><span className="flex items-center gap-1.5"><Settings2 className="size-3.5 text-brand" /> {event.event_code}</span></div>
              <div className="mt-4 flex gap-2"><Link to={`/e/${event.event_code}`} className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-full bg-brand px-4 py-2 text-xs font-bold text-white hover:bg-brand-dark">Mở sự kiện <ChevronRight className="size-3.5" /></Link><Link to={`/dashboard/events/${event.id}`} className="rounded-full border border-brand/30 px-4 py-2 text-xs font-bold text-brand hover:bg-blush">Quản lý</Link></div>
            </article>
  );
}

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const client = useQueryClient();
  const { data: result, error, refetch } = useQuery({
    queryKey: ["events", user?.id, "list", page],
    queryFn: ({ signal }) => listEvents(page, signal),
  });
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<DashboardEvent>();
  const createButton = useRef<HTMLButtonElement>(null);

  function closeForm() {
    setCreating(false);
    createButton.current?.focus();
  }

  function handleCreated(event: DashboardEvent) {
    closeForm();
    setCreated(event);
    toast.success(`Đã tạo “${event.title}”. Mã sự kiện: ${event.event_code}`);
    setPage(1);
    void client.invalidateQueries({ queryKey: ["events", user?.id, "list"] });
  }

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
            {user?.role === "admin" && (
              <Link to="/admin" className={buttonVariants({ variant: "outline" }) + " !h-9 !px-3 text-xs"}>
                Quản trị Admin
              </Link>
            )}
            <details className="relative"><summary className="cursor-pointer list-none text-right text-xs font-bold"><span className="sm:hidden">Tài khoản</span><span className="hidden text-right sm:block"><span className="block text-xs font-extrabold">{user?.fullName ?? "Chủ sự kiện"}</span><span className="block text-[11px] text-plum/50">{user?.email}</span></span></summary><div className="absolute right-0 z-20 mt-2 w-48 rounded-xl bg-white p-3 shadow-lg">        <nav aria-label="Quản lý tài khoản" className="grid gap-2">
          <Link className={buttonVariants({variant:"outline"})} to="/profile">Hồ sơ</Link>
          <Link className={buttonVariants({variant:"outline"})} to="/dashboard/assets">Sticker và khung</Link>
          {user?.role === "admin" && <Link className={buttonVariants()} to="/admin">Quản trị hệ thống</Link>}
        </nav></div></details>
            <button type="button" onClick={signOut} aria-label="Đăng xuất" className="rounded-full p-2 text-plum/60 hover:bg-blush hover:text-brand"><LogOut className="size-4" /></button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div><p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Khu vực chủ sự kiện</p><h1 className="mt-2 text-3xl font-extrabold tracking-tight">Những cuộc vui của bạn</h1><p className="mt-2 text-sm text-plum/70">Tạo sự kiện, chia sẻ mã và quản lý album chung.</p></div>
          <div className="flex flex-wrap gap-2">
            <Link to="/dashboard/assets" className={buttonVariants({ variant: "outline" })}>
              <Images className="size-4" /> Kho Sticker & Khung
            </Link>
            <button ref={createButton} type="button" className={buttonVariants()} aria-expanded={creating}
              onClick={() => { setCreated(undefined); setCreating(true); }}><Plus className="size-4" /> Tạo sự kiện mới</button>
          </div>
        </div>

        {creating && <CreateEventForm onCreated={handleCreated} onCancel={closeForm} />}
        {created && <section className="mx-auto my-6 max-w-lg space-y-3 rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-center text-2xl">Sự kiện đã được tạo!</h2><p className="text-center">{created.title}</p>
          <EventInvitation key={created.id} code={created.event_code} qrUrl={created.qr_code_url} />
          <Link className={buttonVariants()} to={`/dashboard/events/${created.id}`}>Cấu hình sự kiện</Link>
          <Button variant="ghost" onClick={() => setCreated(undefined)}>Đóng</Button></section>}

        <section aria-label="Danh sách sự kiện" className="mt-8">
          {error ? (
            <div className="rounded-2xl bg-white p-5">
              <p role="alert" className="mb-3 text-sm text-red-700">Không tải được danh sách sự kiện. {getErrorMessage(error)}</p>
              <Button variant="outline" onClick={() => void refetch()}>Thử lại</Button>
            </div>
          ) : !result ? (
            <p role="status" className="text-sm text-plum/70">Đang tải sự kiện…</p>
          ) : (
            <>
              {result.items.length === 0 ? (
                <p className="rounded-3xl border border-dashed border-brand/30 p-8 text-center text-sm text-plum/70">
                  {page === 1 ? "Bạn chưa có sự kiện nào." : "Trang này chưa có sự kiện."}
                </p>
              ) : (
                <div className="grid gap-5 md:grid-cols-2">
                  {result.items.map((event) => <EventCard key={event.id} event={event} />)}
                </div>
              )}
              {(page > 1 || result.total > result.size) && (
                <nav aria-label="Phân trang sự kiện" className="mt-6 flex items-center justify-center gap-3 text-sm">
                  <Button variant="outline" disabled={page === 1} onClick={() => setPage(page - 1)}>Trang trước</Button>
                  <span>Trang {page}</span>
                  <Button variant="outline" disabled={page * result.size >= result.total} onClick={() => setPage(page + 1)}>Trang sau</Button>
                </nav>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  );
}
