import { z } from "zod";

const email = z.string().trim().email("Email chưa đúng định dạng");

export const registerSchema = z
  .object({
    fullName: z.string().trim().min(2, "Nhập họ tên của bạn"),
    email,
    password: z.string().min(8, "Mật khẩu cần ít nhất 8 ký tự"),
    confirmPassword: z.string().min(1, "Nhập lại mật khẩu để xác nhận"),
  })
  .refine((d) => d.password === d.confirmPassword, {
    path: ["confirmPassword"],
    message: "Mật khẩu nhập lại chưa khớp",
  });

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Nhập mật khẩu của bạn"),
  remember: z.boolean(),
});

export const forgotSchema = z.object({ email });

export type RegisterValues = z.infer<typeof registerSchema>;
export type LoginValues = z.infer<typeof loginSchema>;
export type ForgotValues = z.infer<typeof forgotSchema>;
