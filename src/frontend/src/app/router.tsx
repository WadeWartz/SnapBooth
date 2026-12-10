import { Navigate, Link, createBrowserRouter } from "react-router-dom";
import LandingPage from "@/features/landing/LandingPage";
import RegisterPage from "@/features/auth/RegisterPage";
import LoginPage from "@/features/auth/LoginPage";
import ForgotPasswordPage from "@/features/auth/ForgotPasswordPage";
import DashboardPage from "@/features/events/DashboardPage";
import EventPage from "@/features/events/EventPage";
import JoinPage from "@/features/join/JoinPage";
import { useAuthStore } from "@/stores/authStore";

function Placeholder({ title }: { title: string }) {
  return (
    <div className="grid min-h-screen place-items-center bg-blush p-6 text-center">
      <div>
        <h1 className="text-2xl font-extrabold">{title}</h1>
        <p className="mt-2 text-sm text-plum/70">Trang này chưa được làm.</p>
        <Link to="/" className="mt-4 inline-block text-sm font-extrabold text-brand hover:underline">Về trang chủ</Link>
      </div>
    </div>
  );
}

function ProtectedDashboard() {
  const token = useAuthStore((state) => state.token);
  return token ? <DashboardPage /> : <Navigate to="/login" replace />;
}

export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/forgot-password", element: <ForgotPasswordPage /> },
  { path: "/join", element: <JoinPage /> },
  { path: "/join/:code", element: <EventPage /> },
  { path: "/e/:code", element: <EventPage /> },
  { path: "/dashboard", element: <ProtectedDashboard /> },
  { path: "*", element: <Placeholder title="Không tìm thấy trang" /> },
]);
