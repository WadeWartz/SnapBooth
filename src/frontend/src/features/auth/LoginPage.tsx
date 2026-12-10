import { useEffect, useRef, useState } from "react";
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
import { getErrorMessage, loginHost, loginWithGoogle } from "./api";
import { loginSchema, type LoginValues } from "./schemas";

interface GoogleCredentialResponse {
  credential?: string;
}

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (config: {
            client_id: string;
            callback: (response: GoogleCredentialResponse) => void;
          }) => void;
          renderButton: (
            parent: HTMLElement,
            options: Record<string, string | number>,
          ) => void;
        };
      };
    };
  }
}

export default function LoginPage() {
  const navigate = useNavigate();
  const expired = useAuthStore(s => s.expired);
  const setAuth = useAuthStore((s) => s.setAuth);
  const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim() ?? "";
  const googleBtnRef = useRef<HTMLDivElement | null>(null);
  const [googleBusy, setGoogleBusy] = useState(false);
  const [googleReady, setGoogleReady] = useState(false);

  const { register, handleSubmit, getValues, formState: { errors, isSubmitting } } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { remember: true },
  });

  useEffect(() => {
    if (!googleClientId || !googleBtnRef.current) return;
    let cancelled = false;

    const handleCredential = async (response: GoogleCredentialResponse) => {
      if (!response.credential) {
        toast.error("Không nhận được mã xác thực từ Google.");
        return;
      }
      setGoogleBusy(true);
      try {
        const remember = getValues("remember") ?? true;
        const { token, user, refreshToken } = await loginWithGoogle(response.credential, remember);
        setAuth(token, user, remember, refreshToken);
        toast.success(`Chào mừng ${user.fullName} quay lại!`);
        navigate(user.role === "admin" ? "/admin" : "/dashboard");
      } catch (e) {
        toast.error(getErrorMessage(e));
      } finally {
        setGoogleBusy(false);
      }
    };

    const renderGoogleButton = () => {
      if (cancelled || !googleBtnRef.current || !window.google?.accounts?.id) return;
      googleBtnRef.current.innerHTML = "";
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: (res) => { void handleCredential(res); },
      });
      window.google.accounts.id.renderButton(googleBtnRef.current, {
        type: "standard",
        theme: "outline",
        size: "large",
        shape: "pill",
        text: "continue_with",
        locale: "vi",
        width: googleBtnRef.current.offsetWidth || 340,
      });
      setGoogleReady(true);
    };

    if (window.google?.accounts?.id) {
      renderGoogleButton();
      return () => { cancelled = true; };
    }

    const existing = document.querySelector<HTMLScriptElement>('script[src="https://accounts.google.com/gsi/client"]');
    if (existing) {
      existing.addEventListener("load", renderGoogleButton);
      return () => {
        cancelled = true;
        existing.removeEventListener("load", renderGoogleButton);
      };
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = renderGoogleButton;
    document.head.appendChild(script);

    return () => { cancelled = true; };
  }, [googleClientId, getValues, navigate, setAuth]);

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

        <Button type="submit" size="lg" disabled={isSubmitting || googleBusy}>
          {isSubmitting ? <><Loader2 className="size-4 animate-spin" /> Đang đăng nhập…</> : <>Đăng nhập <ArrowRight className="size-4" /></>}
        </Button>
      </form>

      <div className="my-5 flex items-center gap-3 text-[11px] text-plum/40">
        <span className="h-px flex-1 bg-black/10" /> hoặc <span className="h-px flex-1 bg-black/10" />
      </div>

      <div className="mb-3">
        {googleClientId ? (
          <div className="relative flex min-h-12 w-full items-center justify-center">
            <div ref={googleBtnRef} className={`flex w-full justify-center ${googleBusy ? "pointer-events-none opacity-60" : ""}`} />
            {(!googleReady || googleBusy) && (
              <div className="pointer-events-none absolute inset-0 flex items-center justify-center rounded-full bg-white/80 text-xs font-bold text-plum/70">
                <Loader2 className="mr-2 size-4 animate-spin" />
                {googleBusy ? "Đang xác thực Google…" : "Đang tải nút Google…"}
              </div>
            )}
          </div>
        ) : (
          <Button
            type="button"
            variant="outline"
            size="lg"
            className="w-full"
            onClick={() => toast.info("Chưa cấu hình VITE_GOOGLE_CLIENT_ID trong src/frontend/.env để kích hoạt đăng nhập Google.")}
          >
            <span aria-hidden="true" className="grid size-5 place-items-center rounded-full border border-black/10 font-extrabold text-brand">G</span>
            Tiếp tục với Google
          </Button>
        )}
      </div>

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
