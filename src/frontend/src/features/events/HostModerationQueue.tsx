import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/features/auth/api";
import { listEventModerationPhotos, updateEventPhotoStatus, type ModerationPhoto, type PhotoStatus } from "@/features/album/moderationApi";
import type { DashboardEvent } from "./api";

const tabs: { id: PhotoStatus; label: string }[] = [
  { id: "pending", label: "Chờ duyệt" },
  { id: "approved", label: "Đã duyệt" },
  { id: "hidden", label: "Đã ẩn / từ chối" },
];

export default function HostModerationQueue({ event }: { event: DashboardEvent }) {
  const [tab, setTab] = useState<PhotoStatus>("pending");
  const [selectedId, setSelectedId] = useState<string>();
  const client = useQueryClient();
  const queryKey = ["event-moderation-photos", event.id];
  const photos = useQuery({ queryKey, queryFn: () => listEventModerationPhotos(event.id), refetchInterval: 10000 });
  const mutation = useMutation({
    mutationFn: ({ photoId, status }: { photoId: string; status: PhotoStatus }) => updateEventPhotoStatus(event.id, photoId, status),
    onSuccess: async (result) => {
      await Promise.all([
        client.invalidateQueries({ queryKey }),
        client.invalidateQueries({ queryKey: ["event-photos", event.event_code] }),
      ]);
      toast.success(`Ảnh đã chuyển sang trạng thái “${result.status}”.`);
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const visible = (photos.data ?? []).filter((photo) => tab === "hidden"
    ? photo.status === "hidden" || photo.status === "rejected"
    : photo.status === tab);

  const selected = visible.find(photo => photo.id === selectedId) ?? visible[0];

  function actions(photo: ModerationPhoto) {
    if (photo.status === "pending") return <>
      <Button disabled={mutation.isPending} onClick={() => mutation.mutate({ photoId: photo.id, status: "approved" })}>Duyệt</Button>
      <Button variant="outline" disabled={mutation.isPending} onClick={() => mutation.mutate({ photoId: photo.id, status: "rejected" })}>Từ chối</Button>
      <Button variant="outline" disabled={mutation.isPending} onClick={() => mutation.mutate({ photoId: photo.id, status: "hidden" })}>Ẩn</Button>
    </>;
    if (photo.status === "approved") return <Button variant="outline" disabled={mutation.isPending}
      onClick={() => mutation.mutate({ photoId: photo.id, status: "hidden" })}>Ẩn ảnh</Button>;
    return <Button disabled={mutation.isPending}
      onClick={() => mutation.mutate({ photoId: photo.id, status: "approved" })}>Khôi phục ảnh</Button>;
  }

  return <section aria-labelledby="host-moderation-title" className="rounded-3xl bg-white p-5 shadow-sm sm:p-6">
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div><h2 id="host-moderation-title" className="text-xl font-extrabold">Bàn duyệt ảnh</h2>
        <p className="mt-1 text-sm text-plum/65">Ảnh thuộc sự kiện này · thay đổi được lưu trên máy chủ</p></div>
      <Button variant="outline" disabled={photos.isFetching} onClick={() => void photos.refetch()}>Làm mới</Button>
    </div>
    <div role="tablist" aria-label="Lọc trạng thái ảnh" className="my-4 flex flex-wrap gap-2">
      {tabs.map(({ id, label }) => <button key={id} role="tab" aria-selected={tab === id}
        onClick={() => { setTab(id); setSelectedId(undefined); }}
        className={`min-h-10 rounded-full px-4 text-sm font-bold ${tab === id ? "bg-brand text-white" : "bg-blush text-plum"}`}>
        {label} ({(photos.data ?? []).filter((photo) => id === "hidden"
          ? photo.status === "hidden" || photo.status === "rejected"
          : photo.status === id).length})
      </button>)}
    </div>
    {photos.isError ? <div role="alert" className="rounded-xl bg-red-50 p-4 text-sm text-red-800">
      Không tải được hàng đợi kiểm duyệt. <button className="font-bold underline" onClick={() => void photos.refetch()}>Thử lại</button>
    </div> : photos.isPending ? <p role="status">Đang tải ảnh…</p>
      : visible.length === 0 ? <p className="rounded-xl bg-blush/60 p-5 text-center text-sm">Không có ảnh trong mục này.</p>
      : <div className="grid items-start gap-4 md:grid-cols-[minmax(0,2fr)_minmax(13rem,1fr)]">
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">{visible.map(photo =>
          <button key={photo.id} type="button" aria-pressed={selected?.id === photo.id} className="overflow-hidden rounded-lg border border-plum/10 bg-white text-left aria-pressed:border-brand aria-pressed:ring-1 aria-pressed:ring-brand"
            onClick={() => setSelectedId(photo.id)}>
            <img className="aspect-[4/3] w-full object-cover" src={photo.image_url} alt={`Ảnh của ${photo.uploader_name}`} />
            <span className="block truncate px-2 py-2 text-sm font-bold">{photo.uploader_name}</span>
          </button>)}</div>
        {selected && <aside className="space-y-3 rounded-xl border border-plum/10 p-4 md:sticky md:top-4">
          <h3 className="text-lg font-bold">Chi tiết ảnh</h3>
          <img className="max-h-72 w-full rounded-lg bg-lilac object-contain" src={selected.image_url} alt={`Bản xem trước của ${selected.uploader_name}`} />
          <p>{selected.uploader_name}</p><time className="text-xs text-plum/65" dateTime={selected.created_at}>{new Date(selected.created_at).toLocaleString("vi-VN")}</time>
          <div className="flex flex-wrap gap-2">{actions(selected)}</div></aside>}
      </div>}
  </section>;
}
