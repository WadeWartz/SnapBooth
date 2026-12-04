import { z } from "zod";

const email = z.string().trim().email("Email chưa đúng định dạng");

export const registerSchema = z
  .object({
    fullName: z.string().trim().min(2, "Nhập họ tên của bạn"),
    email,
    password: z
      .string()
      .min(8, "Mật khẩu cần ít nhất 8 ký tự")
      .max(128, "Mật khẩu tối đa 128 ký tự")
      .regex(/\d/, "Mật khẩu cần ít nhất 1 chữ số")
      .regex(/[!@#$%^&*(),.?":{}|<>\-_=+[\]\\;'/`~]/, "Mật khẩu cần ít nhất 1 ký tự đặc biệt"),
    confirmPassword: z.string().min(1, "Nhập lại mật khẩu để xác nhận"),
    termsAccepted: z.boolean().refine((v) => v, {
      message: "Bạn cần đồng ý với điều khoản dịch vụ và chính sách bảo mật",
    }),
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
