import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Loader2, QrCode } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { useAuthStore } from "@/stores/authStore";
import { AuthLayout, Field } from "./AuthLayout";
import { getErrorMessage, loginHost } from "./api";
import { loginSchema, type LoginValues } from "./schemas";

export default function LoginPage() {
  const navigate = useNavigate();
  const expired = useAuthStore(s => s.expired);
  const setAuth = useAuthStore((s) => s.setAuth);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { remember: true },
  });

  const onSubmit = async (values: LoginValues) => {
    try {
      const { token, user, refreshToken } = await loginHost(values);
      setAuth(token, user, values.remember, refreshToken);
      toast.success(`Chào mừng ${user.fullName} quay lại!`);
      navigate(user.role === "admin" ? "/admin" : "/dashboard");
    } catch (e) {
      toast.error(getErrorMessage(e));
    }
  };

  return (
    <AuthLayout
      eyebrow="Gặp nhau. Chụp thôi. Giữ mãi."
      title="Quay lại với những niềm vui."
      intro="Album vẫn ở đây. Những khoảnh khắc mới đang chờ bạn mở lời mời tiếp theo."
    >
      <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Tài khoản chủ sự kiện</p>
      <h2 className="mt-2 text-2xl font-extrabold">Chào bạn trở lại!</h2>
      <p className="mt-1 text-sm text-plum/70">Đăng nhập để tạo sự kiện và quản lý những album của bạn.</p>

      {expired && <p role="alert" className="mt-3 rounded-xl bg-blush p-3 text-sm">Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.</p>}
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-4">
        <Field id="email" label="Email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" placeholder="ban@vidu.vn" aria-invalid={!!errors.email}
            aria-describedby={errors.email ? "email-error" : undefined} {...register("email")} />
        </Field>
        <Field id="password" label="Mật khẩu" error={errors.password?.message}>
          <PasswordInput id="password" autoComplete="current-password" placeholder="Nhập mật khẩu của bạn" aria-invalid={!!errors.password}
            aria-describedby={errors.password ? "password-error" : undefined} {...register("password")} />
        </Field>

        <div className="flex items-center justify-between text-xs">
          <label className="flex cursor-pointer items-center gap-2 text-plum/70">
            <input type="checkbox" className="size-4 accent-brand" {...register("remember")} /> Ghi nhớ đăng nhập
          </label>
          <Link to="/forgot-password" className="font-extrabold text-brand hover:underline">Quên mật khẩu?</Link>
        </div>

        <Button type="submit" size="lg" disabled={isSubmitting}>
          {isSubmitting ? <><Loader2 className="size-4 animate-spin" /> Đang đăng nhập…</> : <>Đăng nhập <ArrowRight className="size-4" /></>}
        </Button>
      </form>

      <div className="my-5 flex items-center gap-3 text-[11px] text-plum/40">
        <span className="h-px flex-1 bg-black/10" /> hoặc <span className="h-px flex-1 bg-black/10" />
      </div>

      <Button
        type="button"
        variant="outline"
        size="lg"
        className="w-full"
        onClick={() => toast.info("Đăng nhập Google sẽ khả dụng sau khi tích hợp OAuth/API.")}
      >
        <span aria-hidden="true" className="grid size-5 place-items-center rounded-full border border-black/10 font-extrabold text-brand">G</span>
        Tiếp tục với Google
      </Button>

      <Link to="/join" className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-full border border-brand/30 text-sm font-bold text-brand transition-colors hover:bg-blush">
        Vào với tư cách khách <QrCode className="size-4" />
      </Link>
      <p className="mt-2 text-center text-[11px] text-plum/50">Có mã sự kiện? Vào chụp ngay, không cần tài khoản.</p>

      <p className="mt-5 text-center text-xs text-plum/70">
        Chưa có tài khoản? <Link to="/register" className="font-extrabold text-brand hover:underline">Đăng ký</Link>
      </p>
    </AuthLayout>
  );
}
