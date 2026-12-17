import { useState } from "react";
import { Link, NavLink, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Workspace, card, input, navLink } from "@/components/ui/workspace";
import { getErrorMessage } from "@/features/auth/api";
import { AssetLibraryContent } from "@/features/assets/AssetLibrary";
import type { PhotoStatus } from "@/features/album/moderationApi";
import {
  deleteAdminEvent,
  getAdminEvents,
  getAdminOverview,
  getAdminPhotos,
  getAdminReports,
  getHosts,
  getLiveEvents,
  setAdminPhotoStatus,
  setHostStatus,
  setReportStatus as updateReportStatus,
} from "./api";

const photoTabs: { id: PhotoStatus; label: string }[] = [
  { id: "pending", label: "Chờ duyệt" },
  { id: "approved", label: "Đã duyệt" },
  { id: "rejected", label: "Đã từ chối" },
  { id: "hidden", label: "Đã ẩn" },
];

export default function AdminPortal() {
  const { section } = useParams();
  const client = useQueryClient();
  const [query, setQuery] = useState("");
  const [hostStatus, setHostStatusFilter] = useState<"all" | "active" | "suspended">("all");
  const [photoStatus, setPhotoStatus] = useState<PhotoStatus>("pending");
  const [selectedReportId, setSelectedReportId] = useState<string>();
  const [reportStatus, setReportStatus] = useState<"pending" | "reviewed" | "dismissed">("pending");
  const [suspendTarget, setSuspendTarget] = useState<{ id: string; name: string }>();
  const [reason, setReason] = useState("");
  const [eventQuery, setEventQuery] = useState("");
  const [eventStatusFilter, setEventStatusFilter] = useState<"all" | "draft" | "active" | "locked" | "archived">("all");
  const [deleteEventTarget, setDeleteEventTarget] = useState<{ id: string; title: string; code: string }>();
  const [deleteEventReason, setDeleteEventReason] = useState("");

  const overview = useQuery({
    queryKey: ["admin-overview"],
    queryFn: getAdminOverview,
    enabled: !section,
    refetchInterval: 15000,
    refetchIntervalInBackground: false,
  });
  const liveEvents = useQuery({
    queryKey: ["admin-live-events"],
    queryFn: getLiveEvents,
    enabled: !section,
    refetchInterval: 15000,
    refetchIntervalInBackground: false,
  });
  const hosts = useQuery({
    queryKey: ["admin-hosts", query, hostStatus],
    queryFn: () => getHosts(query, hostStatus),
    enabled: section === "hosts",
  });
  const photos = useQuery({
    queryKey: ["admin-photos", photoStatus],
    queryFn: () => getAdminPhotos(photoStatus),
    enabled: section === "photos",
  });
  const reports = useQuery({
    queryKey: ["admin-reports", reportStatus],
    queryFn: () => getAdminReports(reportStatus),
    enabled: section === "reports",
  });
  const adminEvents = useQuery({
    queryKey: ["admin-events", eventQuery, eventStatusFilter],
    queryFn: () => getAdminEvents(eventQuery, eventStatusFilter),
    enabled: section === "events",
  });

  const hostMutation = useMutation({
    mutationFn: ({ id, active, reason: explanation }: { id: string; active: boolean; reason?: string }) => setHostStatus(id, active, explanation),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ["admin-hosts"] }),
        client.invalidateQueries({ queryKey: ["admin-overview"] }),
      ]);
      setSuspendTarget(undefined);
      setReason("");
      toast.success("Đã cập nhật trạng thái tài khoản Host.");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const photoMutation = useMutation({
    mutationFn: ({ id, status, currentStatus }: { id: string; status: PhotoStatus; currentStatus?: PhotoStatus }) =>
      setAdminPhotoStatus(id, status, currentStatus),
    onSuccess: async (result) => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ["admin-photos"] }),
        client.invalidateQueries({ queryKey: ["admin-overview"] }),
        client.invalidateQueries({ queryKey: ["admin-live-events"] }),
      ]);
      toast.success(`Ảnh đã chuyển sang trạng thái “${result.status}”.`);
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const reportMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: "reviewed" | "dismissed" }) => updateReportStatus(id, status),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ["admin-reports"] }),
        client.invalidateQueries({ queryKey: ["admin-photos"] }),
        client.invalidateQueries({ queryKey: ["admin-overview"] }),
      ]);
      toast.success("Đã cập nhật kết quả xử lý báo cáo.");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const deleteEventMutation = useMutation({
    mutationFn: ({ id, reason: delReason }: { id: string; reason?: string }) => deleteAdminEvent(id, delReason),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ["admin-events"] }),
        client.invalidateQueries({ queryKey: ["admin-live-events"] }),
        client.invalidateQueries({ queryKey: ["admin-overview"] }),
      ]);
      setDeleteEventTarget(undefined);
      setDeleteEventReason("");
      toast.success("Đã xóa sự kiện vi phạm.");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });

  const selectedReport = reports.data?.find(item => item.id === selectedReportId) ?? reports.data?.[0];
  const links = [["", "Tổng quan"], ["hosts", "Host"], ["events", "Sự kiện"], ["photos", "Kiểm duyệt"], ["reports", "Báo cáo"], ["assets", "Kho tài nguyên"]];
  return <Workspace title="Quản trị SnapBooth">
    <div className="admin-console"><nav aria-label="Điều hướng quản trị" className="flex flex-wrap gap-2">
      {links.map(([path, label]) => <NavLink end key={path}
        className={navLink + " aria-[current=page]:bg-blush"}
        to={path ? `/admin/${path}` : "/admin"}>{label}</NavLink>)}
    </nav><div className="min-w-0">

    {section === "hosts" ? <section className="mt-5 space-y-4">
      <div className={card}><h2 className="text-xl font-extrabold">Tài khoản Host</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_auto]">
          <input aria-label="Tìm Host" placeholder="Tìm tên hoặc email" className={input} value={query} onChange={(event) => setQuery(event.target.value)} />
          <select aria-label="Trạng thái tài khoản" className={input} value={hostStatus}
            onChange={(event) => setHostStatusFilter(event.target.value as typeof hostStatus)}>
            <option value="all">Tất cả</option><option value="active">Đang hoạt động</option><option value="suspended">Đã khóa</option>
          </select>
        </div>
      </div>
      {suspendTarget && <form className={card} onSubmit={(event) => {
        event.preventDefault();
        if (reason.trim()) hostMutation.mutate({ id: suspendTarget.id, active: false, reason: reason.trim() });
      }}>
        <h3 className="font-bold">Khóa tài khoản {suspendTarget.name}</h3>
        <label className="mt-3 block text-sm">Lý do khóa
          <textarea required maxLength={500} className={input} value={reason} onChange={(event) => setReason(event.target.value)} />
        </label>
        <div className="mt-3 flex gap-2">
          <Button disabled={!reason.trim() || hostMutation.isPending}>{hostMutation.isPending ? "Đang lưu…" : "Xác nhận khóa"}</Button>
          <Button type="button" variant="outline" onClick={() => { setSuspendTarget(undefined); setReason(""); }}>Hủy</Button>
        </div>
      </form>}
      {hosts.isError ? <LoadError message="Không tải được danh sách Host." onRetry={() => void hosts.refetch()} />
        : hosts.isPending ? <p role="status">Đang tải tài khoản…</p>
        : hosts.data?.length ? <div className="overflow-x-auto rounded-2xl bg-white shadow-sm">
          <table className="w-full min-w-[48rem] text-left text-sm">
            <caption className="sr-only">Danh sách tài khoản Host</caption>
            <thead><tr className="border-b border-black/10 text-xs text-plum/60">
              <th scope="col" className="px-4 py-3">Host</th>
              <th scope="col" className="px-4 py-3">Email</th>
              <th scope="col" className="px-4 py-3">Trạng thái</th>
              <th scope="col" className="px-4 py-3">Ngày tạo</th>
              <th scope="col" className="px-4 py-3 text-right">Thao tác</th>
            </tr></thead>
            <tbody>{hosts.data.map((host) => <tr key={host.id} className="border-b border-black/5 last:border-0">
              <td className="px-4 py-3 font-extrabold">{host.name}</td>
              <td className="px-4 py-3">{host.email}</td>
              <td className="px-4 py-3">{host.is_active ? "Đang hoạt động" : "Đã khóa"}</td>
              <td className="px-4 py-3">{new Date(host.created_at).toLocaleDateString("vi-VN")}</td>
              <td className="px-4 py-3 text-right">
                {host.is_active
                  ? <Button variant="outline" disabled={hostMutation.isPending} onClick={() => { setSuspendTarget({ id: host.id, name: host.name }); setReason(""); }}>Khóa</Button>
                  : <Button disabled={hostMutation.isPending} onClick={() => hostMutation.mutate({ id: host.id, active: true })}>Mở khóa</Button>}
              </td>
            </tr>)}</tbody>
          </table>
        </div> : <p className={card}>Không tìm thấy tài khoản Host.</p>}
    </section> : section === "events" ? <section className="mt-5 space-y-4">
      <div className={card}><h2 className="text-xl font-extrabold">Quản lý sự kiện của Host</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_auto]">
          <input aria-label="Tìm sự kiện" placeholder="Tìm tên sự kiện, mã phòng hoặc Host" className={input} value={eventQuery} onChange={(event) => setEventQuery(event.target.value)} />
          <select aria-label="Trạng thái sự kiện" className={input} value={eventStatusFilter}
            onChange={(event) => setEventStatusFilter(event.target.value as typeof eventStatusFilter)}>
            <option value="all">Tất cả</option>
            <option value="active">Đang hoạt động</option>
            <option value="draft">Bản nháp</option>
            <option value="locked">Đã khóa</option>
            <option value="archived">Đã lưu trữ</option>
          </select>
        </div>
      </div>
      {deleteEventTarget && <form className={card} onSubmit={(event) => {
        event.preventDefault();
        deleteEventMutation.mutate({ id: deleteEventTarget.id, reason: deleteEventReason });
      }}>
        <h3 className="font-bold text-red-700">Xóa sự kiện “{deleteEventTarget.title}” ({deleteEventTarget.code})</h3>
        <p className="mt-1 text-sm text-plum/70">Sự kiện sẽ bị xóa mềm và ngừng truy cập ngay lập tức.</p>
        <label className="mt-3 block text-sm">Lý do xóa (vi phạm chính sách)
          <textarea maxLength={500} placeholder="Ví dụ: Nội dung vi phạm chính sách cộng đồng" className={input} value={deleteEventReason} onChange={(event) => setDeleteEventReason(event.target.value)} />
        </label>
        <div className="mt-3 flex gap-2">
          <Button disabled={deleteEventMutation.isPending}>{deleteEventMutation.isPending ? "Đang xóa…" : "Xác nhận xóa sự kiện"}</Button>
          <Button type="button" variant="outline" onClick={() => { setDeleteEventTarget(undefined); setDeleteEventReason(""); }}>Hủy</Button>
        </div>
      </form>}
      {adminEvents.isError ? <LoadError message="Không tải được danh sách sự kiện." onRetry={() => void adminEvents.refetch()} />
        : adminEvents.isPending ? <p role="status">Đang tải sự kiện…</p>
        : adminEvents.data?.length ? <div className="overflow-x-auto rounded-2xl bg-white shadow-sm">
          <table className="w-full min-w-[52rem] text-left text-sm">
            <caption className="sr-only">Danh sách sự kiện của Host</caption>
            <thead><tr className="border-b border-black/10 text-xs text-plum/60">
              <th scope="col" className="px-4 py-3">Sự kiện</th>
              <th scope="col" className="px-4 py-3">Host</th>
              <th scope="col" className="px-4 py-3">Trạng thái</th>
              <th scope="col" className="px-4 py-3">Ảnh / Khách</th>
              <th scope="col" className="px-4 py-3">Ngày tạo</th>
              <th scope="col" className="px-4 py-3 text-right">Thao tác</th>
            </tr></thead>
            <tbody>{adminEvents.data.map((ev) => <tr key={ev.id} className="border-b border-black/5 last:border-0">
              <td className="px-4 py-3"><strong>{ev.title}</strong><span className="ml-2 font-mono text-xs text-plum/60">{ev.event_code}</span></td>
              <td className="px-4 py-3"><div>{ev.host_full_name}</div><div className="text-xs text-plum/60">{ev.host_email}</div></td>
              <td className="px-4 py-3">{ev.status}</td>
              <td className="px-4 py-3">{ev.photo_count} ảnh · {ev.guest_count} khách</td>
              <td className="px-4 py-3">{new Date(ev.created_at).toLocaleDateString("vi-VN")}</td>
              <td className="px-4 py-3 text-right">
                <Button variant="outline" disabled={deleteEventMutation.isPending} onClick={() => { setDeleteEventTarget({ id: ev.id, title: ev.title, code: ev.event_code }); setDeleteEventReason(""); }}>Xóa sự kiện</Button>
              </td>
            </tr>)}</tbody>
          </table>
        </div> : <p className={card}>Không tìm thấy sự kiện nào.</p>}
    </section> : section === "photos" ? <section className="mt-5 space-y-4">
      <div role="tablist" aria-label="Lọc trạng thái ảnh" className="flex flex-wrap gap-2">
        {photoTabs.map(({ id, label }) => <button key={id} role="tab" aria-selected={photoStatus === id}
          onClick={() => setPhotoStatus(id)} className={`min-h-10 rounded-full px-4 text-sm font-bold ${photoStatus === id ? "bg-brand text-white" : "bg-white"}`}>
          {label}
        </button>)}
      </div>
      {photos.isError ? <LoadError message="Không tải được hàng đợi ảnh." onRetry={() => void photos.refetch()} />
        : photos.isPending ? <p role="status">Đang tải ảnh…</p>
        : photos.data?.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{photos.data.map((photo) => <article key={photo.id} className={card}>
          <img src={photo.image_url} alt={`Ảnh của ${photo.uploader_name}`} className="h-56 w-full rounded-xl bg-plum/5 object-contain" />
          <p className="mt-3 font-bold">{photo.uploader_name}</p><p className="text-sm">{photo.event_title} · {photo.event_code}</p>
          <time className="text-xs text-plum/60" dateTime={photo.created_at}>{new Date(photo.created_at).toLocaleString("vi-VN")}</time>
          <div className="mt-3 flex flex-wrap gap-2">
            {photo.status === "pending" && <Button disabled={photoMutation.isPending} onClick={() => photoMutation.mutate({ id: photo.id, status: "approved" })}>Duyệt</Button>}
            {(photo.status === "pending" || photo.status === "approved") && <Button variant="outline" disabled={photoMutation.isPending} onClick={() => photoMutation.mutate({ id: photo.id, status: "hidden" })}>Ẩn ảnh</Button>}
            {(photo.status === "hidden" || photo.status === "rejected") && <Button disabled={photoMutation.isPending} onClick={() => photoMutation.mutate({ id: photo.id, status: "approved", currentStatus: photo.status })}>Khôi phục</Button>}
          </div>
        </article>)}</div> : <p className={card}>Không có ảnh trong mục này.</p>}
    </section> : section === "reports" ? <section className="mt-5 space-y-4">
      <div className={card}><h2 className="text-xl font-extrabold">Báo cáo vi phạm</h2>
        <label className="mt-3 block text-sm font-bold">Trạng thái
          <select className={input} value={reportStatus} onChange={(event) => setReportStatus(event.target.value as typeof reportStatus)}>
            <option value="pending">Chờ xử lý</option><option value="reviewed">Đã xử lý</option><option value="dismissed">Đã bỏ qua</option>
          </select>
        </label>
      </div>
      {reports.isError ? <LoadError message="Không tải được báo cáo." onRetry={() => void reports.refetch()} />
        : reports.isPending ? <p role="status">Đang tải báo cáo…</p>
        : selectedReport ? <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1.7fr)_minmax(16rem,1fr)]">
          <div className="grid gap-3 sm:grid-cols-2">{reports.data?.map(report => <button key={report.id}
            aria-pressed={selectedReport.id === report.id} onClick={() => setSelectedReportId(report.id)}
            className="space-y-2 rounded-xl border border-plum/10 bg-white p-3 text-left aria-pressed:border-red-400">
            <img src={report.photo_url} alt={`Ảnh bị báo cáo tại ${report.event_title}`} className="aspect-video w-full rounded-lg object-cover" />
            <strong>{report.event_title}</strong><p className="line-clamp-2 text-sm">{report.reason}</p></button>)}</div>
          <aside className={card}><h3 className="font-bold">Chi tiết báo cáo</h3>
            <img src={selectedReport.photo_url} alt="Ảnh đang xem xét" className="max-h-64 w-full rounded-lg object-contain" />
            <strong>{selectedReport.event_title} · {selectedReport.event_code}</strong><p className="text-sm">Người báo cáo · {selectedReport.reporter_name}</p>
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-950">{selectedReport.reason}</p>
            <time className="text-xs text-plum/65" dateTime={selectedReport.created_at}>{new Date(selectedReport.created_at).toLocaleString("vi-VN")}</time>
            {reportStatus === "pending" && <div className="flex flex-wrap gap-2">
              <Button disabled={reportMutation.isPending} onClick={() => reportMutation.mutate({ id: selectedReport.id, status: "reviewed" })}>Ẩn ảnh và xử lý</Button>
              <Button variant="outline" disabled={reportMutation.isPending} onClick={() => reportMutation.mutate({ id: selectedReport.id, status: "dismissed" })}>Bỏ qua</Button>
            </div>}</aside></div> : <p className={card}>Không có báo cáo trong mục này.</p>}
    </section> : section === "assets" ? <section className="mt-5 space-y-4">
      <AssetLibraryContent mode="admin" />
    </section> : section ? <p className="mt-5 rounded-2xl bg-white p-5">Không tìm thấy mục quản trị.</p>
      : <section className="mt-5 space-y-5">
        {overview.isError ? <LoadError message="Không tải được số liệu quản trị." onRetry={() => void overview.refetch()} />
          : overview.isPending ? <p role="status">Đang tải tổng quan…</p>
          : <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Metric label="Host" value={overview.data.host_count} />
            <Metric label="Sự kiện đang chạy" value={overview.data.active_event_count} />
            <Metric label="Ảnh" value={overview.data.photo_count} />
            <Metric label="Báo cáo chờ xử lý" value={overview.data.pending_report_count} alert={overview.data.pending_report_count > 0} />
            <p className={`col-span-2 rounded-2xl p-4 text-sm font-bold md:col-span-4 ${overview.data.content_safety_status === "clear" ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-900"}`}>
              An toàn nội dung: {overview.data.content_safety_status === "clear" ? "không có báo cáo chờ xử lý" : "cần xem xét báo cáo"}
            </p>
          </div>}
        <section className={card}><div className="flex flex-wrap items-center justify-between gap-3">
          <div><h2 className="text-xl font-extrabold">Sự kiện đang diễn ra</h2><p className="text-sm text-plum/65">Số liệu và sự kiện tự cập nhật mỗi 15 giây khi trang đang mở</p></div>
          <Link to="/admin/hosts" className={navLink}>Quản lý Host</Link>
        </div>
          {liveEvents.isError ? <LoadError message="Không tải được danh sách sự kiện." onRetry={() => void liveEvents.refetch()} />
            : liveEvents.isPending ? <p role="status" className="mt-4">Đang tải sự kiện…</p>
            : liveEvents.data?.length ? <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[36rem] text-left text-sm">
              <thead><tr className="border-b border-black/10 text-xs text-plum/60"><th className="py-2">Sự kiện</th><th>Host</th><th>Khách</th><th>Ảnh duyệt</th></tr></thead>
              <tbody>{liveEvents.data.map((event) => <tr key={event.id} className="border-b border-black/5">
                <td className="py-3"><strong>{event.title}</strong><span className="ml-2 font-mono text-xs">{event.event_code}</span></td>
                <td>{event.host_name}</td><td>{event.guest_count}</td><td>{event.photo_count}</td>
              </tr>)}</tbody>
            </table></div> : <p className="mt-4 text-sm">Hiện không có sự kiện đang chạy.</p>}
        </section>
      </section>}
  </div></div></Workspace>;
}

function Metric({ label, value, alert = false }: { label: string; value: number; alert?: boolean }) {
  return <div className={card}><p className="text-sm">{label}</p>
    <strong className={`mt-2 block text-3xl ${alert ? "text-red-700" : ""}`}>{value}</strong></div>;
}

function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return <div role="alert" className="rounded-2xl bg-red-50 p-5 text-sm text-red-800">
    <p>{message}</p><button className="mt-2 font-bold underline" onClick={onRetry}>Thử lại</button>
  </div>;
}
