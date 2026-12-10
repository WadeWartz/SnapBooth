import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link } from "react-router-dom";
import { ArrowLeft, KeyRound, Loader2, MailCheck, Mail, Send } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthLayout, Field } from "./AuthLayout";
import { getErrorMessage, requestPasswordReset } from "./api";
import { forgotSchema, type ForgotValues } from "./schemas";

export default function ForgotPasswordPage() {
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [devResetToken, setDevResetToken] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<ForgotValues>({
    resolver: zodResolver(forgotSchema),
  });

  const onSubmit = async (values: ForgotValues) => {
    try {
      setDevResetToken(await requestPasswordReset(values) ?? null);
      setSentTo(values.email);
    } catch (e) {
      toast.error(getErrorMessage(e));
    }
  };

  return (
    <AuthLayout
      eyebrow="Gặp nhau. Chụp thôi. Giữ mãi."
      title="Đừng để quên mật khẩu làm lỡ cuộc vui."
      intro="Một bước quay lại với album và những khoảnh khắc của bạn."
    >
      {sentTo ? (
        <div role="status">
          <span className="grid size-11 place-items-center rounded-2xl bg-blush text-brand"><MailCheck className="size-5" /></span>
          <h2 className="mt-4 text-2xl font-extrabold">Kiểm tra hộp thư nhé!</h2>
          <p className="mt-2 text-sm leading-relaxed text-plum/70">
            Nếu <strong className="text-plum">{sentTo}</strong> đã đăng ký, bạn sẽ nhận được đường dẫn đặt lại mật khẩu trong ít phút. Nhớ xem cả thư rác.
          </p>
          {devResetToken && (
            <Link
              to={`/reset-password?token=${encodeURIComponent(devResetToken)}`}
              className="mt-4 inline-block font-bold text-brand underline"
            >
              Mở liên kết đặt lại (môi trường phát triển)
            </Link>
          )}
          <Button variant="outline" size="lg" className="mt-6" onClick={() => {
            setSentTo(null);
            setDevResetToken(null);
          }}>Dùng email khác</Button>
        </div>
      ) : (
        <>
          <span className="grid size-11 place-items-center rounded-2xl bg-blush text-brand"><KeyRound className="size-5" /></span>
          <h2 className="mt-4 text-2xl font-extrabold">Quên mật khẩu?</h2>
          <p className="mt-1 text-sm text-plum/70">Không sao cả. Nhập email đã đăng ký để nhận đường dẫn đặt lại mật khẩu.</p>

          <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-6 space-y-4">
            <Field id="email" label="Email" error={errors.email?.message} hint="Dùng email bạn đã đăng ký tài khoản.">
              <Input id="email" type="email" autoComplete="email" placeholder="ban@vidu.vn" aria-invalid={!!errors.email}
                aria-describedby={errors.email ? "email-error" : undefined} {...register("email")} />
            </Field>
            <Button type="submit" size="lg" disabled={isSubmitting}>
              {isSubmitting ? <><Loader2 className="size-4 animate-spin" /> Đang gửi…</> : <>Gửi link <Send className="size-4" /></>}
            </Button>
          </form>

          <p className="mt-5 flex items-start gap-2 rounded-xl bg-blush/60 p-3 text-xs leading-relaxed text-plum/70">
            <Mail className="mt-0.5 size-3.5 shrink-0 text-brand" />
            Sau khi gửi yêu cầu, hãy kiểm tra hộp thư đến và cả thư rác để tìm đường dẫn đặt lại mật khẩu.
          </p>
        </>
      )}
      <p className="mt-5 text-center">
        <Link to="/login" className="inline-flex items-center gap-1.5 text-xs font-extrabold text-brand hover:underline">
          <ArrowLeft className="size-3.5" /> Quay lại đăng nhập
        </Link>
      </p>
    </AuthLayout>
  );
}
