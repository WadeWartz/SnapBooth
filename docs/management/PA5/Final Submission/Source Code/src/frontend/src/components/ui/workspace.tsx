import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Logo } from "@/components/Logo";
import { Button } from "./button";

export const card = "space-y-4 rounded-xl border border-plum/10 bg-white p-5 shadow-sm sm:p-6";
export const input = "block w-full rounded-xl border border-plum/20 bg-white px-3 py-2 text-plum";
export const navLink = "inline-flex rounded-lg border border-brand/25 bg-white px-4 py-2 text-sm font-bold text-brand hover:bg-blush";

export function Workspace({ title, children, back = "/dashboard", backLabel = "Dashboard" }: {
  title: string; children: ReactNode; back?: string; backLabel?: string;
}) {
  return <main className="min-h-screen bg-cream text-plum">
    <header className="border-b border-plum/10 bg-white"><div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5"><Logo />
    <Link className="text-sm font-bold text-brand" to={back}>← {backLabel}</Link></div></header>
    <div className="mx-auto max-w-7xl space-y-5 px-4 py-7 sm:px-8">
    <h1 className="text-3xl font-extrabold">{title}</h1>{children}
  </div></main>;
}

export function ConfirmAction({ label, description, onConfirm }: { label: string; description: string; onConfirm: () => void }) {
  const [open, setOpen] = useState(false);
  return open ? <div className="my-2 space-y-2 rounded-xl bg-blush p-3 text-sm text-plum">
    <p>{description}</p><div className="flex flex-wrap gap-2"><Button onClick={() => { setOpen(false); onConfirm(); }}>Xác nhận</Button>
    <Button variant="outline" onClick={() => setOpen(false)}>Hủy</Button></div>
  </div> : <Button variant="outline" onClick={() => setOpen(true)}>{label}</Button>;
}
