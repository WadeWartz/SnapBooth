import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, Camera, QrCode, ShieldCheck } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Logo } from "@/components/Logo";

const codeSchema = z.object({
  code: z
    .string()
    .transform((v) => v.replace(/\s+/g, "").toUpperCase())
    .pipe(z.string().min(1, "Vui lòng nhập mã sự kiện.").regex(/^[A-Z0-9]+$/, "Mã sự kiện chỉ gồm chữ và số.")),
});

export default function JoinPage() {
  const { register, handleSubmit, formState: { errors } } = useForm<z.infer<typeof codeSchema>>({
    resolver: zodResolver(codeSchema), defaultValues: { code: "" },
  });
  const navigate = useNavigate();

  const submit = handleSubmit(({ code }) => navigate(`/e/${encodeURIComponent(code.toUpperCase())}`));

  return (
    <div className="min-h-screen bg-blush">
      <header className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <Logo />
        <Link to="/" className="text-xs font-bold text-brand hover:underline">Về trang chủ</Link>
      </header>
      <main className="mx-auto grid min-h-[calc(100vh-4rem)] max-w-6xl place-items-center px-5 py-10">
        <section className="w-full max-w-md rounded-3xl bg-white p-7 shadow-xl ring-1 ring-black/5 sm:p-9">
          <span className="grid size-12 place-items-center rounded-2xl bg-blush text-brand"><QrCode className="size-6" /></span>
          <p className="mt-5 text-[11px] font-extrabold uppercase tracking-widest text-brand">Tham gia cuộc vui</p>
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight">Nhập mã sự kiện</h1>
          <p className="mt-2 text-sm leading-relaxed text-plum/70">
            Nhập mã được chủ sự kiện chia sẻ hoặc quét mã QR để vào phòng chụp.
          </p>
          <form onSubmit={submit} className="mt-7 space-y-3">
            <label htmlFor="event-code" className="text-xs font-extrabold">Mã sự kiện</label>
            <input
              id="event-code"
              {...register("code")}
              aria-invalid={!!errors.code}
              placeholder="Ví dụ: LINH26"
              autoComplete="off"
              required
              className="h-12 w-full rounded-xl border border-black/10 px-4 text-center text-lg font-extrabold tracking-[0.3em] uppercase outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
            />
            {errors.code && <p role="alert" className="text-sm text-red-700">{errors.code.message}</p>}
            <button type="submit" className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full bg-brand text-sm font-bold text-white hover:bg-brand-dark">
              Vào phòng chụp <ArrowRight className="size-4" />
            </button>
          </form>
          <div className="mt-6 grid gap-3 rounded-2xl bg-blush/60 p-4 text-xs text-plum/70">
            <p className="flex items-center gap-2 font-bold text-plum"><Camera className="size-4 text-brand" /> Không cần tạo tài khoản</p>
            <p className="flex items-center gap-2"><ShieldCheck className="size-4 text-brand" /> Ảnh chỉ được chia sẻ trong sự kiện này</p>
          </div>
        </section>
      </main>
    </div>
  );
}
