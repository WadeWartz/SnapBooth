import axios from "axios";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useGuestStore } from "@/stores/guestStore";
import { joinEvent, type PublicEvent } from "./api";

const schema = z.object({ nickname: z.string().trim().max(60, "Biệt danh tối đa 60 ký tự.") });

export default function GuestWelcome({ event, onEnter }: { event: PublicEvent; onEnter: () => void }) {
  const client = useQueryClient();
  const remember = useGuestStore((s) => s.remember);
  const { register, handleSubmit, formState: { errors } } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema), defaultValues: { nickname: "" },
  });
  const join = useMutation({
    mutationFn: (nickname: string) => joinEvent(event.event_code, nickname),
    onSuccess: (joined) => {
      client.setQueryData(["public-event", event.event_code], joined.event);
      remember(joined);
      onEnter();
    },
    onError: (err) => {
      if (axios.isAxiosError(err) && [403, 404].includes(err.response?.status ?? 0)) {
        void client.invalidateQueries({ queryKey: ["public-event", event.event_code] });
      }
    },
  });
  return (
    <form className="mt-5 space-y-3" onSubmit={handleSubmit(({ nickname }) => join.mutate(nickname))}>
      <label className="block text-sm font-bold" htmlFor="nickname">Biệt danh (tùy chọn)</label>
      <Input id="nickname" maxLength={60} placeholder="Để trống để dùng tên khách tự động" {...register("nickname")} />
      {errors.nickname && <p role="alert">{errors.nickname.message}</p>}
      {join.isError && <p role="alert" className="text-sm text-red-700">Chưa thể vào phòng. Vui lòng kiểm tra lại hoặc thử lần nữa.</p>}
      <Button type="submit" size="lg" disabled={join.isPending}>
        {join.isPending ? "Đang vào phòng…" : "Vào phòng chụp"}
      </Button>
    </form>
  );
}
