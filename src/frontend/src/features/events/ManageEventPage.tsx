import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/features/auth/api";
import { useAuthStore } from "@/stores/authStore";
import { changeStatus, deleteEvent, getEvent, regenerateEventQr, statusLabels, updateEvent, type DashboardEvent, type EventStatus, type EventUpdate } from "./api";
import EventInvitation from "./EventInvitation";
import HostAlbum from "./HostAlbum";
import { ConfirmAction } from "@/components/ui/workspace";
import EventSettingsForm from "./EventSettingsForm";

export default function ManageEventPage() {
  const { eventId = "" } = useParams();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const client = useQueryClient();
  const key = ["events", user?.id, "detail", eventId];
  const query = useQuery({ queryKey: key, queryFn: ({ signal }) => getEvent(eventId, signal) });
  const [archiveTarget, setArchiveTarget] = useState<string>();

  async function applyResponse(updated: DashboardEvent) {
    await client.cancelQueries({ queryKey: key });
    client.setQueryData(key, updated);
    void client.invalidateQueries({ queryKey: ["events", user?.id, "list"] });
  }
  const settings = useMutation({
    mutationFn: (changes: EventUpdate) => updateEvent(eventId, changes),
    onSuccess: async (updated) => {
      await applyResponse(updated);
      toast.success("Đã lưu cài đặt sự kiện.");
    },
  });
  const lifecycle = useMutation({
    mutationFn: (status: EventStatus) => changeStatus(eventId, status),
    onSuccess: async (updated) => {
      await applyResponse(updated);
      setArchiveTarget(undefined);
      toast.success(`Trạng thái mới: ${statusLabels[updated.status]}.`);
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const regenerateQr = useMutation({
    mutationFn: () => regenerateEventQr(eventId),
    onSuccess: async (updated) => {
      await applyResponse(updated);
      toast.success("Đã tạo lại mã QR mới.");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const softDelete = useMutation({
    mutationFn: () => deleteEvent(eventId),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["events", user?.id, "list"] });
      toast.success("Đã xóa sự kiện khỏi danh sách.");
      navigate("/dashboard", { replace: true });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const event = query.data;
  const busy = settings.isPending || lifecycle.isPending || regenerateQr.isPending || softDelete.isPending;
  const readOnly = event?.status === "archived" && user?.role !== "admin";

  return (
    <main className="min-h-screen bg-cream px-4 py-8 text-plum sm:px-6">
      <div className="mx-auto max-w-5xl">
        <Link to="/dashboard" className="inline-flex items-center gap-2 text-sm font-bold text-brand">
          <ArrowLeft size={16} /> Danh sách sự kiện
        </Link>
        {query.isError ? (
          <div className="mt-6 space-y-3 rounded-2xl bg-white p-6">
            <p role="alert">Không tải được sự kiện. {getErrorMessage(query.error)}</p>
            <Button variant="outline" onClick={() => void query.refetch()}>Thử lại</Button>
          </div>
        ) : event ? (
          <>
            <header className="my-6">
              <p className="text-sm font-bold text-brand">Quản lý sự kiện</p>
              <h1 className="mt-1 break-words text-3xl font-extrabold sm:text-4xl">{event.title}</h1>
            </header>
            <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
              <EventSettingsForm key={event.id} event={event} disabled={busy || readOnly} onSave={settings.mutateAsync} />
              <aside className="grid gap-5">
                <section className="rounded-3xl bg-white p-6 shadow-sm">
                  <h2 className="text-xl font-extrabold">Trạng thái sự kiện</h2>
                  <p role="status" className="my-3 text-sm font-bold text-brand">{statusLabels[event.status]}</p>
                  {readOnly ? <p className="text-sm">Sự kiện đã lưu trữ. Chỉ Admin có thể mở lại.</p> : (
                    <fieldset disabled={busy} className="flex flex-wrap gap-2">
                      {event.status !== "active" && <Button onClick={() => lifecycle.mutate("active")}>Mở sự kiện</Button>}
                      {event.status === "active" && <Button variant="outline" onClick={() => lifecycle.mutate("locked")}>Khóa sự kiện</Button>}
                      {event.status !== "archived" && archiveTarget !== event.id && (
                        <Button variant="outline" onClick={() => setArchiveTarget(event.id)}>Lưu trữ</Button>
                      )}
                      {archiveTarget === event.id && (
                        <div className="w-full space-y-3 rounded-xl bg-blush p-3">
                          <p className="text-sm">Lưu trữ sẽ đóng sự kiện. Chỉ Admin có thể mở lại.</p>
                          <div className="flex flex-wrap gap-2">
                            <Button onClick={() => lifecycle.mutate("archived")}>Xác nhận lưu trữ</Button>
                            <Button variant="outline" onClick={() => setArchiveTarget(undefined)}>Hủy</Button>
                          </div>
                        </div>
                      )}
                    </fieldset>
                  )}
                </section>
                <EventInvitation
                  code={event.event_code}
                  qrUrl={event.qr_code_url}
                  regenerating={regenerateQr.isPending}
                  onRegenerateQr={async () => { await regenerateQr.mutateAsync(); }}
                />
                <section className="space-y-3 rounded-3xl bg-white p-6"><h2 className="text-xl font-bold">Xóa mềm sự kiện</h2>
                  <ConfirmAction
                    label={softDelete.isPending ? "Đang xóa…" : "Xóa sự kiện"}
                    description={`Xóa “${event.title}” khỏi danh sách sự kiện? Thao tác này khác với lưu trữ.`}
                    onConfirm={async () => { await softDelete.mutateAsync(); }}
                  />
                </section>
              </aside>
            </div>
            <HostAlbum key={event.id} event={event} />
          </>
        ) : <p role="status" className="mt-6">Đang tải sự kiện…</p>}
      </div>
    </main>
  );
}
