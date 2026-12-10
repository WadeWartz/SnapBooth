import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/button";
import { Workspace, card, input } from "@/components/ui/workspace";
import { useAuthStore } from "@/stores/authStore";
import { getErrorMessage } from "./api";
import { changeMyPassword, resetPassword, updateMyProfile } from "./accountApi";

const passwordSchema = z.object({
  current: z.string().optional(),
  password: z.string().min(8, "Dùng ít nhất 8 ký tự.").max(128).regex(/\d/, "Thêm ít nhất một chữ số.").regex(/[!@#$%^&*(),.?":{}|<>\-_=+[\]\\;'/`~]/, "Thêm một ký tự đặc biệt."),
  confirm: z.string(),
}).refine(v => v.password === v.confirm, { path: ["confirm"], message: "Hai mật khẩu chưa khớp." });

function PasswordForm({ changing = false, token }: { changing?: boolean; token?: string }) {
  const [notice, setNotice] = useState("");
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<z.infer<typeof passwordSchema>>({ resolver: zodResolver(passwordSchema) });
  const onSubmit = async (values: z.infer<typeof passwordSchema>) => {
    setNotice("");
    try {
      if (changing) {
        if (!values.current) throw new Error("Hãy nhập mật khẩu hiện tại.");
        await changeMyPassword(values.current, values.password, values.confirm);
        setNotice("Đã đổi mật khẩu thành công.");
      } else {
        if (!token) throw new Error("Liên kết đặt lại mật khẩu không hợp lệ.");
        await resetPassword(token, values.password, values.confirm);
        setNotice("Đã đặt lại mật khẩu. Bạn có thể đăng nhập bằng mật khẩu mới.");
      }
      reset();
    } catch (error) {
      setNotice(getErrorMessage(error));
    }
  };
  return <form className={card} onSubmit={handleSubmit(onSubmit)}>
    <h2 className="text-xl font-bold">{changing ? "Đổi mật khẩu" : "Chọn mật khẩu mới"}</h2>
    {changing && <label className="block">Mật khẩu hiện tại<input required type="password" autoComplete="current-password" className={input} {...register("current")} /></label>}
    <label className="block">Mật khẩu mới<input required type="password" autoComplete="new-password" className={input} {...register("password")} /></label>
    {errors.password && <p role="alert">{errors.password.message}</p>}
    <label className="block">Nhập lại mật khẩu mới<input required type="password" autoComplete="new-password" className={input} {...register("confirm")} /></label>
    {errors.confirm && <p role="alert">{errors.confirm.message}</p>}
    <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Đang lưu…" : "Lưu mật khẩu"}</Button><p role="status">{notice}</p>
  </form>;
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get("token")?.trim();
  return <Workspace title="Đặt lại mật khẩu" back="/login" backLabel="Đăng nhập">
    {token && params.get("error") !== "expired" ? <PasswordForm token={token} /> : <p role="alert">Liên kết bị thiếu hoặc đã hết hạn.</p>}
    <Link className="font-bold text-brand" to="/forgot-password">Yêu cầu liên kết mới</Link>
  </Workspace>;
}

export function Profile() {
  const user = useAuthStore(s => s.user)!;
  const updateUser = useAuthStore(s => s.updateUser);
  const [name, setName] = useState(user.fullName);
  const [notice, setNotice] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);
  return <Workspace title="Hồ sơ tài khoản"><form className={card} onSubmit={async e => {
    e.preventDefault();
    setNotice("");
    if (!name.trim()) {
      setNotice("Hãy nhập tên hiển thị.");
      return;
    }
    setSavingProfile(true);
    try {
      const updatedUser = await updateMyProfile(name.trim());
      updateUser(updatedUser);
      setName(updatedUser.fullName);
      setNotice("Đã lưu hồ sơ.");
    } catch (error) {
      setNotice(getErrorMessage(error));
    } finally {
      setSavingProfile(false);
    }
  }}>
    <p>{user.email}</p><label className="block">Tên hiển thị<input required maxLength={100} className={input} value={name} onChange={e => setName(e.target.value)} /></label>
    <Button disabled={savingProfile}>{savingProfile ? "Đang lưu…" : "Lưu tên"}</Button><p role="status">{notice}</p></form><PasswordForm changing /></Workspace>;
}
