import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getErrorMessage } from "@/features/auth/api";

const schema = z.object({
  nickname: z.string().trim().min(1, "Hãy nhập biệt danh.").max(50, "Biệt danh tối đa 50 ký tự."),
});

export default function GuestNickname({ nickname, onSave }: { nickname: string; onSave: (name: string) => Promise<void> }) {
  const [editing, setEditing] = useState(false);
  const [saveError, setSaveError] = useState("");
  const { register, reset, handleSubmit, formState: { errors, isSubmitting } } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
  });

  if (!editing) return <div className="flex flex-wrap items-center justify-between gap-2">
    <p className="min-w-0 break-words text-sm" aria-live="polite">Bạn đang tham gia với tên <strong>{nickname}</strong>.</p>
    <Button type="button" variant="outline" onClick={() => {
      reset({ nickname });
      setEditing(true);
    }}>Đổi biệt danh</Button>
  </div>;

  return <form className="space-y-2" onSubmit={handleSubmit(async values => {
    setSaveError("");
    try {
      await onSave(values.nickname);
      setEditing(false);
    } catch (error) {
      setSaveError(getErrorMessage(error));
    }
  })}>
    <label htmlFor="room-nickname" className="text-sm font-bold">Biệt danh trong phòng</label>
    <Input id="room-nickname" autoFocus autoComplete="nickname" maxLength={50}
      aria-invalid={Boolean(errors.nickname)} aria-describedby={errors.nickname ? "nickname-error nickname-help" : "nickname-help"}
      {...register("nickname")} />
    <p id="nickname-help" className="text-xs text-plum/70">Tên mới sẽ được cập nhật cho phiên khách và ảnh gửi vào album.</p>
    {errors.nickname && <p id="nickname-error" role="alert" className="text-sm text-red-700">{errors.nickname.message}</p>}
    {saveError && <p role="alert" className="text-sm text-red-700">{saveError}</p>}
    <div className="flex gap-2">
      <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Đang lưu…" : "Lưu biệt danh"}</Button>
      <Button type="button" variant="outline" onClick={() => setEditing(false)}>Hủy</Button>
    </div>
  </form>;
}
