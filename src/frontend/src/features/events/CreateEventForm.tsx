import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { eventBasics } from "./schemas";
import type { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getErrorMessage } from "@/features/auth/api";
import { createEvent, type DashboardEvent } from "./api";

interface Props {
  onCreated: (event: DashboardEvent) => void;
  onCancel: () => void;
}

export default function CreateEventForm({ onCreated, onCancel }: Props) {
  const { register, watch, handleSubmit, formState: { errors } } = useForm<z.infer<typeof eventBasics>>({
    resolver: zodResolver(eventBasics),
    defaultValues: { title: "", description: "" },
  });
  const { mutate, isPending: saving, error } = useMutation({ mutationFn: createEvent, onSuccess: onCreated });

  return (
    <form id="create-event" onSubmit={handleSubmit((values) => mutate(values))} aria-labelledby="create-heading"
      className="mt-6 grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(16rem,0.65fr)] rounded-xl bg-white p-6 shadow-sm ring-1 ring-black/5">
      <div className="space-y-4"><h2 id="create-heading" className="text-xl font-extrabold">Tạo sự kiện mới</h2>
      <div>
        <label htmlFor="event-title" className="mb-1.5 block text-sm font-bold">Tên sự kiện</label>
        <Input id="event-title" autoFocus required maxLength={150} aria-invalid={!!errors.title} {...register("title")} />
        {errors.title && <p role="alert">{errors.title.message}</p>}
      </div>
      <div>
        <label htmlFor="event-description" className="mb-1.5 block text-sm font-bold">Mô tả (tùy chọn)</label>
        <textarea id="event-description" rows={3} maxLength={2000} {...register("description")}
          className="w-full rounded-xl border border-black/10 px-3.5 py-2 text-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20" />
      </div>
      {error && <p role="alert" className="text-sm text-red-700">{getErrorMessage(error)}</p>}
      <div className="flex gap-2">
        <Button type="submit" disabled={saving}>{saving ? "Đang lưu…" : "Lưu sự kiện"}</Button>
        <Button type="button" variant="outline" disabled={saving} onClick={onCancel}>Hủy</Button>
      </div>
      </div><aside className="self-start rounded-xl bg-blush p-5"><p className="mb-3 text-xs font-bold">Xem trước lời mời</p><div className="auth-story rounded-lg p-5 text-white"><h3 className="break-words text-xl">{watch("title") || "Tên sự kiện"}</h3><p className="mt-2 break-words text-sm">{watch("description")}</p></div></aside>
    </form>
  );
}
