import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Sparkles } from "lucide-react";
import { Logo } from "@/components/Logo";
import { Photo } from "@/components/Photo";

/* Khung dùng chung cho register / login / reset password */
export function AuthLayout({ eyebrow, title, intro, children }: { eyebrow: string; title: ReactNode; intro: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-blush">
      <header className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between px-5">
        <Logo />
        <Link to="/" className="inline-flex items-center gap-1.5 text-xs font-bold text-brand hover:underline">
          <ArrowLeft className="size-3.5" /> Về trang chủ
        </Link>
      </header>

      <main className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-10 px-5 py-8 lg:grid-cols-[1fr_30rem]">
        <section className="hidden lg:block">
          <p className="text-[11px] font-extrabold uppercase tracking-widest text-brand">{eyebrow}</p>
          <h1 className="mt-3 max-w-md text-4xl font-extrabold leading-tight tracking-tight text-plum">{title}</h1>
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-plum/70">{intro}</p>
          <div className="relative mt-10 h-72 max-w-sm" aria-hidden>
            <div className="absolute left-0 top-4 w-28 -rotate-6 space-y-1.5 bg-white p-2 shadow-xl">
              {[1, 2, 3].map((n) => <Photo key={n} src={`/landing/p${n}.jpg`} className="aspect-[4/3]" />)}
            </div>
            <div className="absolute left-36 top-0 w-40 rotate-3 bg-white p-2 pb-3 shadow-xl">
              <Photo src="/landing/p4.jpg" className="aspect-[4/5]" />
              <p className="mt-1.5 text-center text-[10px] font-extrabold text-brand">một tấm nữa nhé ♡</p>
            </div>
          </div>
          <p className="mt-6 flex items-center gap-1.5 text-xs text-plum/60">
            <Sparkles className="size-3.5 text-brand" /> Khách tham gia không cần tài khoản, không cần cài ứng dụng.
          </p>
        </section>

        <div className="w-full rounded-3xl bg-white p-6 shadow-xl ring-1 ring-black/5 sm:p-8">{children}</div>
      </main>

      <footer className="mx-auto flex w-full max-w-6xl justify-between px-5 py-5 text-[11px] text-plum/50">
        <span>© 2026 SnapBooth. Những khoảnh khắc thuộc về bạn.</span>
        <span className="hidden sm:inline">Một chút vui, một album đẹp.</span>
      </footer>
    </div>
  );
}

export function Field({ id, label, error, hint, children }: { id: string; label: string; error?: string; hint?: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-extrabold">{label}</label>
      {children}
      {error ? <p id={`${id}-error`} role="alert" className="mt-1.5 text-xs font-semibold text-red-600">{error}</p>
        : hint && <p className="mt-1.5 text-[11px] text-plum/50">{hint}</p>}
    </div>
  );
}
