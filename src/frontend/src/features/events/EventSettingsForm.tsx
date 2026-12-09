import { useForm } from "react-hook-form";
import { useMemo, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import type { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Field } from "@/features/auth/AuthLayout";
import { getErrorMessage } from "@/features/auth/api";
import type { DashboardEvent, EventUpdate } from "./api";
import { layoutIds, settingsSchema } from "./schemas";

type Settings = z.infer<typeof settingsSchema>;
const layoutNames = { single: "Ảnh đơn", "1x4": "Dải 1×4", "2x2": "Lưới 2×2", polaroid: "Polaroid" };

function localTime(value?: string | null) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

function formValues(event: DashboardEvent): Settings {
  return {
    title: event.title,
    description: event.description ?? "",
    start_time: localTime(event.start_time),
    end_time: localTime(event.end_time),
    countdown_sec: event.countdown_sec === 3 || event.countdown_sec === 10 ? event.countdown_sec : 5,
    allowed_layouts: layoutIds.filter((id) => event.allowed_layouts.includes(id)),
    is_moderated: event.is_moderated,
  };
}

interface Props {
  event: DashboardEvent;
  disabled: boolean;
  onSave: (changes: EventUpdate) => Promise<DashboardEvent>;
}

export default function EventSettingsForm({ event, disabled, onSave }: Props) {
  const values = useMemo(() => formValues(event), [event]);
  const [countdownMode, setCountdownMode] = useState<"fixed" | "choose">("fixed");
  const { register, handleSubmit, reset, setError, setValue, watch, formState: { errors, isDirty, dirtyFields, isSubmitting } } = useForm<Settings>({
    resolver: zodResolver(settingsSchema),
    values,
    resetOptions: { keepDirtyValues: true },
  });
  const selectedLayouts = watch("allowed_layouts") ?? [];
  const countdownValue = watch("countdown_sec");
  const allLayoutsSelected = layoutIds.every((id) => selectedLayouts.includes(id));

  function updateCountdown(value: string) {
    const seconds = Number(value);
    if (seconds === 3 || seconds === 5 || seconds === 10) {
      setValue("countdown_sec", seconds, { shouldDirty: true, shouldValidate: true });
    }
  }

  function toggleAllLayouts(checked: boolean) {
    setValue("allowed_layouts", checked ? [...layoutIds] : [], {
      shouldDirty: true,
      shouldValidate: true,
    });
  }

  async function save(values: Settings) {
    const changes: EventUpdate = {};
    if (dirtyFields.title) changes.title = values.title;
    if (dirtyFields.description) changes.description = values.description || null;
    if (dirtyFields.allowed_layouts) changes.allowed_layouts = values.allowed_layouts;
    if (dirtyFields.countdown_sec) changes.countdown_sec = values.countdown_sec;
    if (dirtyFields.is_moderated) changes.is_moderated = values.is_moderated;
    for (const field of ["start_time", "end_time"] as const) {
      if (dirtyFields[field]) changes[field] = values[field] ? new Date(values[field]).toISOString() : null;
    }
    try {
      reset(formValues(await onSave(changes)));
      setCountdownMode("fixed");
    } catch (error) {
      setError("root", { message: getErrorMessage(error) });
    }
  }

  return (
    <form onSubmit={handleSubmit(save)} aria-labelledby="settings-title" className="rounded-3xl bg-white p-6 shadow-sm sm:p-8">
      <h2 id="settings-title" className="mb-5 text-xl font-extrabold">Cài đặt sự kiện</h2>
      <fieldset disabled={disabled || isSubmitting} className="min-w-0 space-y-5 disabled:opacity-70">
        <Field id="event-title" label="Tên sự kiện" error={errors.title?.message}>
          <Input id="event-title" maxLength={150} required {...register("title")} />
        </Field>
        <Field id="description" label="Mô tả (tùy chọn)" error={errors.description?.message}>
          <textarea id="description" rows={3} maxLength={2000} {...register("description")}
            className="w-full rounded-xl border border-black/10 p-3 text-sm focus:border-brand" />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="start_time" label="Bắt đầu (giờ địa phương)">
            <Input id="start_time" type="datetime-local" {...register("start_time")} />
          </Field>
          <Field id="end_time" label="Kết thúc (giờ địa phương)" error={errors.end_time?.message}>
            <Input id="end_time" type="datetime-local" {...register("end_time")} />
          </Field>
        </div>
        <fieldset>
          <legend className="mb-2 text-xs font-extrabold">Bố cục cho phép</legend>
          <div className="flex flex-wrap gap-2">
            <label className="flex items-center gap-2 rounded-xl border border-brand/30 bg-blush/40 px-3 py-2 text-sm font-bold">
              <input
                type="checkbox"
                checked={allLayoutsSelected}
                ref={(element) => {
                  if (element) element.indeterminate = selectedLayouts.length > 0 && !allLayoutsSelected;
                }}
                onChange={(event) => toggleAllLayouts(event.target.checked)}
                className="accent-brand"
              />
              Tất cả
            </label>
            {layoutIds.map((id) => (
              <label key={id} className="flex items-center gap-2 rounded-xl border border-black/10 px-3 py-2 text-sm">
                <input type="checkbox" value={id} {...register("allowed_layouts")} className="accent-brand" />
                {layoutNames[id]}
              </label>
            ))}
          </div>
          {errors.allowed_layouts && <p role="alert" className="mt-2 text-xs text-red-700">{errors.allowed_layouts.message}</p>}
        </fieldset>
        <Field id="countdown" label="Đếm ngược trước khi chụp">
          <input type="hidden" {...register("countdown_sec", { valueAsNumber: true })} />
          <select
            id="countdown"
            value={countdownMode === "choose" ? "choose" : countdownValue}
            onChange={(event) => {
              if (event.target.value === "choose") {
                setCountdownMode("choose");
                return;
              }
              setCountdownMode("fixed");
              updateCountdown(event.target.value);
            }}
            className="rounded-xl border border-black/10 px-3 py-2 text-sm"
          >
            {[3, 5, 10].map((n) => <option key={n} value={n}>{n} giây</option>)}
            <option value="choose">Tự chọn</option>
          </select>
        </Field>
        <label className="flex items-center gap-2 text-sm font-bold">
          <input type="checkbox" className="accent-brand" {...register("is_moderated")} /> Duyệt ảnh trước khi hiển thị
        </label>
        {errors.root && <p role="alert" className="text-sm text-red-700">{errors.root.message}</p>}
        <Button type="submit" disabled={!isDirty || disabled || isSubmitting}>{isSubmitting ? "Đang lưu…" : "Lưu thay đổi"}</Button>
      </fieldset>
    </form>
  );
}
