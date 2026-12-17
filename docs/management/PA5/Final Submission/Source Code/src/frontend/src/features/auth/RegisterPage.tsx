import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PasswordInput } from "@/components/ui/password-input";
import { AuthLayout, Field } from "./AuthLayout";
import { getErrorMessage, registerHost } from "./api";
import { registerSchema, type RegisterValues } from "./schemas";

export default function RegisterPage() {
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { termsAccepted: false },
  });

  const onSubmit = async (values: RegisterValues) => {
    try {
      await registerHost(values);
      toast.success("Tạo tài khoản thành công. Đăng nhập để bắt đầu nhé!");
      navigate("/login");
    } catch (e) {
      toast.error(getErrorMessage(e));
    }
  };

  return (
    <AuthLayout
      eyebrow="Gặp nhau. Chụp thôi. Giữ mãi."
      title={<>Một lời mời nhỏ.<br />Một album thật riêng.</>}
      intro="Bắt đầu với tài khoản chủ sự kiện. Rồi rủ những người bạn quý cùng tạo nên một album chung."
    >
      <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">Dành cho người tạo sự kiện</p>
      <h2 className="mt-2 text-2xl font-extrabold">Mở đầu một cuộc vui.</h2>
      <p className="mt-1 text-sm text-plum/70">Đăng ký tài khoản để tạo sự kiện, quản lý ảnh và lưu giữ kỷ niệm của mọi người.</p>

      <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-4">
        <Field id="fullName" label="Họ tên" error={errors.fullName?.message}>
          <Input id="fullName" autoComplete="name" placeholder="Tên mọi người gọi bạn" aria-invalid={!!errors.fullName}
            aria-describedby={errors.fullName ? "fullName-error" : undefined} {...register("fullName")} />
        </Field>
        <Field id="email" label="Email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" placeholder="ban@vidu.vn" aria-invalid={!!errors.email}
            aria-describedby={errors.email ? "email-error" : undefined} {...register("email")} />
        </Field>
        <Field id="password" label="Mật khẩu" error={errors.password?.message} hint="Ít nhất 8 ký tự, gồm ít nhất 1 chữ số và 1 ký tự đặc biệt.">
          <PasswordInput id="password" autoComplete="new-password" placeholder="Tạo mật khẩu của bạn" aria-invalid={!!errors.password}
            aria-describedby={errors.password ? "password-error" : undefined} {...register("password")} />
        </Field>
        <Field id="confirmPassword" label="Nhập lại mật khẩu" error={errors.confirmPassword?.message}>
          <PasswordInput id="confirmPassword" autoComplete="new-password" placeholder="Nhập lại mật khẩu của bạn" aria-invalid={!!errors.confirmPassword}
            aria-describedby={errors.confirmPassword ? "confirmPassword-error" : undefined} {...register("confirmPassword")} />
        </Field>

        <div>
          <label className="flex cursor-pointer items-start gap-2 text-xs text-plum/70">
            <input
              type="checkbox"
              className="mt-0.5 size-4 shrink-0 accent-brand"
              aria-invalid={!!errors.termsAccepted}
              aria-describedby={errors.termsAccepted ? "termsAccepted-error" : undefined}
              {...register("termsAccepted")}
            />
            <span>Tôi đồng ý với Điều khoản dịch vụ và Chính sách bảo mật.</span>
          </label>
          {errors.termsAccepted?.message && (
            <p id="termsAccepted-error" className="mt-1 text-xs font-medium text-red-600">
              {errors.termsAccepted.message}
            </p>
          )}
        </div>

        <Button type="submit" size="lg" disabled={isSubmitting}>
          {isSubmitting ? <><Loader2 className="size-4 animate-spin" /> Đang tạo tài khoản…</> : <>Đăng ký <ArrowRight className="size-4" /></>}
        </Button>
      </form>

      <p className="mt-5 flex items-start gap-2 rounded-xl bg-blush/60 p-3 text-xs leading-relaxed text-plum/70">
        <Sparkles className="mt-0.5 size-3.5 shrink-0 text-brand" />
        Bạn là người tạo và quản lý sự kiện. Khách tham gia bằng mã không cần tài khoản.
      </p>
      <p className="mt-5 text-center text-xs text-plum/70">
        Đã có tài khoản? <Link to="/login" className="font-extrabold text-brand hover:underline">Đăng nhập</Link>
      </p>
    </AuthLayout>
  );
}
