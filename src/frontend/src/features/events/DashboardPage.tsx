import { useEffect, useState, type FormEvent } from "react";
import {
  CalendarDays,
  ChevronRight,
  Copy,
  FolderDown,
  Images,
  Loader2,
  LogOut,
  Plus,
  QrCode,
  RefreshCw,
  Settings2,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Logo } from "@/components/Logo";
import { getErrorMessage } from "@/features/auth/api";
import { downloadEventAlbumZip } from "@/features/camera/api";
import { useAuthStore } from "@/stores/authStore";
import {
  createHostEvent,
  deleteHostEvent,
  listHostEvents,
  regenerateEventQr,
  updateHostEventStatus,
  type AllowedLayout,
  type EventStatus,
  type HostEvent,
} from "./api";

const STATUS_LABELS: Record<EventStatus, string> = {
  draft: "Bản nháp",
  active: "Đang hoạt động",
  locked: "Đã khóa",
  archived: "Đã lưu trữ",
};

const LAYOUT_OPTIONS: { id: AllowedLayout; label: string }[] = [
  { id: "single", label: "Single (1 ảnh)" },
  { id: "polaroid", label: "Polaroid (1 ảnh)" },
  { id: "1x4", label: "Strip 1x4 (4 ảnh)" },
  { id: "2x2", label: "Grid 2x2 (4 ảnh)" },
];

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);
  const navigate = useNavigate();

  const [events, setEvents] = useState<HostEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);

  // Create form state
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [countdownSec, setCountdownSec] = useState<3 | 5 | 10>(5);
  const [status, setStatus] = useState<EventStatus>("active");
  const [selectedLayouts, setSelectedLayouts] = useState<AllowedLayout[]>(["single", "1x4", "2x2", "polaroid"]);
  const [isCreating, setIsCreating] = useState(false);
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [downloadingEventId, setDownloadingEventId] = useState<string | null>(null);
  const [qrEvent, setQrEvent] = useState<HostEvent | null>(null);
  const [isRegeneratingQr, setIsRegeneratingQr] = useState(false);

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    listHostEvents()
      .then((items) => {
        if (active) setEvents(items);
      })
      .catch((err) => {
        if (active) toast.error(getErrorMessage(err));
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const signOut = () => {
    logout();
    navigate("/");
  };

  const toggleLayout = (layout: AllowedLayout) => {
    setSelectedLayouts((prev) =>
      prev.includes(layout)
        ? prev.length > 1
          ? prev.filter((item) => item !== layout)
          : prev
        : [...prev, layout],
    );
  };

  const handleCreateEvent = async (e: FormEvent) => {
    e.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      toast.error("Vui lòng nhập tên sự kiện.");
      return;
    }

    try {
      setIsCreating(true);
      const created = await createHostEvent({
        title: trimmedTitle,
        description: description.trim() || undefined,
        status,
        countdown_sec: countdownSec,
        allowed_layouts: selectedLayouts,
      });
      setEvents((prev) => [created, ...prev]);
      toast.success(`Đã tạo sự kiện "${created.title}" (Mã: ${created.event_code})`);
      setTitle("");
      setDescription("");
      setCountdownSec(5);
      setStatus("active");
      setSelectedLayouts(["single", "1x4", "2x2", "polaroid"]);
      setShowCreateModal(false);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setIsCreating(false);
    }
  };

  const handleToggleStatus = async (event: HostEvent) => {
    const nextStatus: EventStatus = event.status === "active" ? "locked" : "active";
    try {
      setUpdatingId(event.id);
      const updated = await updateHostEventStatus(event.id, nextStatus);
      setEvents((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      toast.success(`Đã chuyển sự kiện "${updated.title}" sang trạng thái ${STATUS_LABELS[updated.status]}.`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setUpdatingId(null);
    }
  };

  const handleCopyCode = async (code: string) => {
    try {
      await navigator.clipboard.writeText(code);
      toast.success(`Đã sao chép mã phòng: ${code}`);
    } catch {
      toast.info(`Mã phòng: ${code}`);
    }
  };

  const handleDownloadZip = async (event: HostEvent) => {
    try {
      setDownloadingEventId(event.id);
      const result = await downloadEventAlbumZip(event.id);
      if (result.partial && result.skipped_photos > 0) {
        toast.warning(`Đã tải album "${event.title}" (bỏ qua ${result.skipped_photos} ảnh lỗi).`);
      } else {
        toast.success(`Đã tải xuống album ZIP "${event.title}" (${result.processed_photos} ảnh).`);
      }
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setDownloadingEventId(null);
    }
  };

  const handleRegenerateQr = async (event: HostEvent) => {
    try {
      setIsRegeneratingQr(true);
      const updated = await regenerateEventQr(event.id);
      setEvents((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setQrEvent(updated);
      toast.success("Đã tạo lại mã QR cho sự kiện.");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setIsRegeneratingQr(false);
    }
  };

  const handleDeleteEvent = async (event: HostEvent) => {
    if (!window.confirm(`Xóa sự kiện "${event.title}" (${event.event_code})? Sự kiện sẽ bị ẩn khỏi danh sách và khách không thể truy cập nữa.`)) {
      return;
    }
    try {
      setDeletingId(event.id);
      await deleteHostEvent(event.id);
      setEvents((prev) => prev.filter((item) => item.id !== event.id));
      toast.success(`Đã xóa sự kiện "${event.title}".`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="min-h-screen bg-cream">
      <header className="border-b border-black/5 bg-white/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Logo />
          <div className="flex items-center gap-4">
            <span className="hidden text-right sm:block">
              <span className="block text-xs font-extrabold">{user?.fullName ?? "Chủ sự kiện"}</span>
              <span className="block text-[11px] text-plum/50">{user?.email}</span>
            </span>
            <button
              type="button"
              onClick={signOut}
              aria-label="Đăng xuất"
              className="rounded-full p-2 text-plum/60 hover:bg-blush hover:text-brand"
            >
              <LogOut className="size-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-5 py-10">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Khu vực chủ sự kiện</p>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight">Những cuộc vui của bạn</h1>
            <p className="mt-2 text-sm text-plum/70">Tạo sự kiện, chia sẻ mã và quản lý album chung.</p>
          </div>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white hover:bg-brand-dark"
          >
            <Plus className="size-4" /> Tạo sự kiện mới
          </button>
        </div>

        {isLoading ? (
          <div className="mt-12 flex items-center justify-center gap-2 text-sm text-plum/60">
            <Loader2 className="size-4 animate-spin text-brand" /> Đang tải danh sách sự kiện…
          </div>
        ) : events.length === 0 ? (
          <div className="mt-10 rounded-3xl bg-white p-10 text-center shadow-sm ring-1 ring-black/5">
            <p className="text-base font-extrabold text-plum">Bạn chưa có sự kiện nào</p>
            <p className="mt-2 text-sm text-plum/60">
              Bấm nút <strong>Tạo sự kiện mới</strong> để tạo mã phòng và mở photobooth ngay.
            </p>
            <button
              type="button"
              onClick={() => setShowCreateModal(true)}
              className="mt-5 inline-flex items-center gap-2 rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white hover:bg-brand-dark"
            >
              <Plus className="size-4" /> Tạo sự kiện đầu tiên
            </button>
          </div>
        ) : (
          <div className="mt-8 grid gap-5 md:grid-cols-2">
            {events.map((event) => (
              <article key={event.id} className="rounded-3xl bg-white p-5 shadow-sm ring-1 ring-black/5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <span className="rounded-full bg-blush px-3 py-1 text-[10px] font-extrabold text-brand">
                      {STATUS_LABELS[event.status] ?? event.status}
                    </span>
                    <h2 className="mt-3 text-xl font-extrabold">{event.title}</h2>
                    {event.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-plum/65">{event.description}</p>
                    )}
                    <p className="mt-2 flex items-center gap-1.5 text-xs text-plum/60">
                      <CalendarDays className="size-3.5" />{" "}
                      {new Date(event.created_at).toLocaleDateString("vi-VN", {
                        day: "2-digit",
                        month: "2-digit",
                        year: "numeric",
                      })}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setQrEvent(event)}
                    title="Xem mã QR sự kiện"
                    className="rounded-xl bg-lilac p-3 text-brand transition-colors hover:bg-blush"
                  >
                    <QrCode className="size-5" />
                  </button>
                </div>

                <div className="mt-5 grid grid-cols-3 gap-2 border-y border-black/5 py-4 text-xs">
                  <span className="flex items-center gap-1.5">
                    <Images className="size-3.5 text-brand" /> {event.photo_count} ảnh
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Users className="size-3.5 text-brand" /> {event.guest_count} khách
                  </span>
                  <button
                    type="button"
                    onClick={() => handleCopyCode(event.event_code)}
                    className="flex items-center gap-1.5 font-bold hover:text-brand"
                  >
                    <Settings2 className="size-3.5 text-brand" /> {event.event_code}
                    <Copy className="size-3 opacity-60" />
                  </button>
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  <Link
                    to={`/e/${event.event_code}`}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-full bg-brand px-4 py-2 text-xs font-bold text-white hover:bg-brand-dark"
                  >
                    Mở sự kiện <ChevronRight className="size-3.5" />
                  </Link>
                  {event.photo_count > 0 && (
                    <button
                      type="button"
                      disabled={downloadingEventId === event.id}
                      onClick={() => handleDownloadZip(event)}
                      className="inline-flex items-center gap-1.5 rounded-full border border-black/10 bg-cream px-3.5 py-2 text-xs font-bold text-plum hover:border-brand/40 hover:text-brand disabled:opacity-50"
                    >
                      {downloadingEventId === event.id ? (
                        <>
                          <Loader2 className="size-3.5 animate-spin" /> Đang nén…
                        </>
                      ) : (
                        <>
                          <FolderDown className="size-3.5" /> Tải ZIP
                        </>
                      )}
                    </button>
                  )}
                  {event.status !== "archived" && (
                    <button
                      type="button"
                      disabled={updatingId === event.id}
                      onClick={() => handleToggleStatus(event)}
                      className="rounded-full border border-brand/30 px-4 py-2 text-xs font-bold text-brand hover:bg-blush disabled:opacity-50"
                    >
                      {updatingId === event.id
                        ? "Đang lưu…"
                        : event.status === "active"
                          ? "Khóa phòng"
                          : "Mở hoạt động"}
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={deletingId === event.id}
                    onClick={() => handleDeleteEvent(event)}
                    title="Xóa sự kiện"
                    aria-label={`Xóa sự kiện ${event.title}`}
                    className="grid size-9 place-items-center rounded-full border border-black/10 text-plum/60 hover:border-red-300 hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                  >
                    {deletingId === event.id ? <Loader2 className="size-3.5 animate-spin" /> : <Trash2 className="size-3.5" />}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </main>

      {qrEvent && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="event-qr-title"
        >
          <div className="w-full max-w-sm rounded-3xl bg-white p-6 text-center shadow-2xl ring-1 ring-black/5">
            <div className="flex items-center justify-between">
              <div className="text-left">
                <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Mã QR sự kiện</p>
                <h2 id="event-qr-title" className="mt-0.5 text-lg font-extrabold">{qrEvent.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => setQrEvent(null)}
                aria-label="Đóng"
                className="rounded-full p-2 text-plum/60 hover:bg-blush hover:text-brand"
              >
                <X className="size-4" />
              </button>
            </div>

            <div className="mt-5 flex justify-center rounded-2xl bg-cream p-5">
              {qrEvent.qr_code_url ? (
                <img
                  src={qrEvent.qr_code_url}
                  alt={`Mã QR phòng ${qrEvent.event_code}`}
                  className="size-52 rounded-xl bg-white p-2 object-contain shadow-xs"
                />
              ) : (
                <div className="grid size-52 place-items-center text-xs text-plum/60">
                  Chưa có ảnh QR. Bấm "Tạo lại mã QR".
                </div>
              )}
            </div>

            <p className="mt-3 text-xs text-plum/70">
              Mã phòng: <strong className="tracking-widest text-brand">{qrEvent.event_code}</strong>
            </p>

            <div className="mt-5 flex flex-wrap justify-center gap-2">
              <button
                type="button"
                onClick={() => handleCopyCode(qrEvent.event_code)}
                className="inline-flex items-center gap-1.5 rounded-full bg-brand px-4 py-2 text-xs font-bold text-white hover:bg-brand-dark"
              >
                <Copy className="size-3.5" /> Sao chép mã
              </button>
              <button
                type="button"
                disabled={isRegeneratingQr}
                onClick={() => handleRegenerateQr(qrEvent)}
                className="inline-flex items-center gap-1.5 rounded-full border border-brand/30 px-4 py-2 text-xs font-bold text-brand hover:bg-blush disabled:opacity-50"
              >
                <RefreshCw className={`size-3.5 ${isRegeneratingQr ? "animate-spin" : ""}`} />
                {isRegeneratingQr ? "Đang tạo…" : "Tạo lại QR"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showCreateModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="create-event-title"
        >
          <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl ring-1 ring-black/5 sm:p-7">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Sự kiện mới</p>
                <h2 id="create-event-title" className="mt-1 text-xl font-extrabold">
                  Tạo phòng Photobooth
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                aria-label="Đóng"
                className="rounded-full p-2 text-plum/60 hover:bg-blush hover:text-brand"
              >
                <X className="size-4" />
              </button>
            </div>

            <form onSubmit={handleCreateEvent} className="mt-5 space-y-4">
              <div>
                <label htmlFor="event-title" className="block text-xs font-extrabold text-plum">
                  Tên sự kiện <span className="text-red-500">*</span>
                </label>
                <input
                  id="event-title"
                  type="text"
                  required
                  maxLength={150}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Ví dụ: Sinh nhật của Linh, Tiệc cuối năm..."
                  className="mt-1.5 h-11 w-full rounded-xl border border-black/10 px-3.5 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
                />
              </div>

              <div>
                <label htmlFor="event-desc" className="block text-xs font-extrabold text-plum">
                  Mô tả ngắn (không bắt buộc)
                </label>
                <textarea
                  id="event-desc"
                  rows={2}
                  maxLength={500}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Lời nhắn cho khách tham gia sự kiện..."
                  className="mt-1.5 w-full rounded-xl border border-black/10 p-3 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="event-countdown" className="block text-xs font-extrabold text-plum">
                    Đếm ngược chụp ảnh
                  </label>
                  <select
                    id="event-countdown"
                    value={countdownSec}
                    onChange={(e) => setCountdownSec(Number(e.target.value) as 3 | 5 | 10)}
                    className="mt-1.5 h-11 w-full rounded-xl border border-black/10 bg-white px-3 text-sm outline-none focus:border-brand"
                  >
                    <option value={3}>3 giây</option>
                    <option value={5}>5 giây</option>
                    <option value={10}>10 giây</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="event-status" className="block text-xs font-extrabold text-plum">
                    Trạng thái ban đầu
                  </label>
                  <select
                    id="event-status"
                    value={status}
                    onChange={(e) => setStatus(e.target.value as EventStatus)}
                    className="mt-1.5 h-11 w-full rounded-xl border border-black/10 bg-white px-3 text-sm outline-none focus:border-brand"
                  >
                    <option value="active">Hoạt động ngay</option>
                    <option value="draft">Bản nháp</option>
                  </select>
                </div>
              </div>

              <div>
                <span className="block text-xs font-extrabold text-plum">Bố cục cho phép</span>
                <div className="mt-2 grid grid-cols-2 gap-2">
                  {LAYOUT_OPTIONS.map((opt) => {
                    const checked = selectedLayouts.includes(opt.id);
                    return (
                      <label
                        key={opt.id}
                        className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition-colors ${
                          checked ? "border-brand bg-blush/60 text-brand" : "border-black/10 text-plum/70"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleLayout(opt.id)}
                          className="size-4 accent-brand"
                        />
                        {opt.label}
                      </label>
                    );
                  })}
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="rounded-full border border-black/10 px-5 py-2.5 text-xs font-bold text-plum/70 hover:bg-black/5"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={isCreating}
                  className="inline-flex items-center gap-2 rounded-full bg-brand px-5 py-2.5 text-xs font-bold text-white hover:bg-brand-dark disabled:opacity-50"
                >
                  {isCreating ? (
                    <>
                      <Loader2 className="size-3.5 animate-spin" /> Đang tạo…
                    </>
                  ) : (
                    <>
                      <Plus className="size-3.5" /> Tạo sự kiện
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
