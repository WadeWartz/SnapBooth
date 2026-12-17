import { api } from "@/lib/api";
import type { AuthUser } from "@/stores/authStore";

interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  role: AuthUser["role"];
}

function toAuthUser(user: UserResponse): AuthUser {
  return {
    id: user.id,
    email: user.email,
    fullName: user.full_name,
    role: user.role,
  };
}

export async function updateMyProfile(fullName: string): Promise<AuthUser> {
  const { data } = await api.patch<{ data: UserResponse }>("/users/me", {
    full_name: fullName,
  });
  return toAuthUser(data.data);
}

export async function changeMyPassword(currentPassword: string, newPassword: string, confirmPassword: string) {
  await api.post("/users/me/change-password", {
    current_password: currentPassword,
    new_password: newPassword,
    confirm_password: confirmPassword,
  });
}

export async function resetPassword(token: string, newPassword: string, confirmPassword: string) {
  await api.post("/auth/reset-password", {
    token,
    new_password: newPassword,
    confirm_password: confirmPassword,
  });
}
