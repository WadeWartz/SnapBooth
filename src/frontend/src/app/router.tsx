import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Link, Outlet, createBrowserRouter, useParams } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";

const LandingPage = lazy(() => import("@/features/landing/LandingPage"));
const RegisterPage = lazy(() => import("@/features/auth/RegisterPage"));
const LoginPage = lazy(() => import("@/features/auth/LoginPage"));
const ForgotPasswordPage = lazy(() => import("@/features/auth/ForgotPasswordPage"));
const DashboardPage = lazy(() => import("@/features/events/DashboardPage"));
const ManageEventPage = lazy(() => import("@/features/events/ManageEventPage"));
const EventPage = lazy(() => import("@/features/events/EventPage"));
const JoinPage = lazy(() => import("@/features/join/JoinPage"));
const Profile = lazy(async () => {
  const module = await import("@/features/auth/AccountPages");
  return { default: module.Profile };
});
const ResetPassword = lazy(async () => {
  const module = await import("@/features/auth/AccountPages");
  return { default: module.ResetPassword };
});
const AdminPortal = lazy(() => import("@/features/admin/AdminPortal"));
const AssetLibrary = lazy(() => import("@/features/assets/AssetLibrary"));
const LiveWall = lazy(() => import("@/features/wall/LiveWall"));
const EventAlbumPage = lazy(() => import("@/features/album/EventAlbumPage"));
const PhotoExportPage = lazy(() => import("@/features/camera/PhotoExportPage"));

function LazyPage({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={
      <main className="grid min-h-screen place-items-center bg-cream text-plum">
        <p role="status">Đang mở trang…</p>
      </main>
    }>
      {children}
    </Suspense>
  );
}

function AdminRoute() {
  const user = useAuthStore(s => s.user);
  const token = useAuthStore(s => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return user?.role === "admin" ? <LazyPage><AdminPortal /></LazyPage> : <main className="mx-auto max-w-lg space-y-4 p-8">
    <h1 className="text-2xl font-bold">Bạn không có quyền quản trị</h1><Link className="text-brand underline" to="/dashboard">Về Dashboard</Link>
  </main>;
}

function Placeholder({ title }: { title: string }) {
  return (
    <div className="grid min-h-screen place-items-center bg-blush p-6 text-center">
      <div>
        <h1 className="text-2xl font-extrabold">{title}</h1>
        <p className="mt-2 text-sm text-plum/70">Hãy kiểm tra lại đường dẫn hoặc quay về trang chủ.</p>
        <Link to="/" className="mt-4 inline-block text-sm font-extrabold text-brand hover:underline">Về trang chủ</Link>
      </div>
    </div>
  );
}

function HostRoutes() {
  const token = useAuthStore((state) => state.token);
  const role = useAuthStore((state) => state.user?.role);
  return token && (role === "host" || role === "admin") ? <Outlet /> : <Navigate to="/login" replace />;
}

function InvitationRoute() {
  const { code = "" } = useParams();
  return <Navigate to={`/e/${encodeURIComponent(code.trim().toUpperCase())}`} replace />;
}

export const router = createBrowserRouter([
  { path: "/", element: <LazyPage><LandingPage /></LazyPage> },
  { path: "/register", element: <LazyPage><RegisterPage /></LazyPage> },
  { path: "/login", element: <LazyPage><LoginPage /></LazyPage> },
  { path: "/forgot-password", element: <LazyPage><ForgotPasswordPage /></LazyPage> },
  { path: "/join", element: <LazyPage><JoinPage /></LazyPage> },
  { path: "/reset-password", element: <LazyPage><ResetPassword /></LazyPage> },
  { path: "/admin/:section?", element: <AdminRoute /> },
  { path: "/wall/:code", element: <LazyPage><LiveWall /></LazyPage> },
  { path: "/profile", element: <HostRoutes />, children: [{ index: true, element: <LazyPage><Profile /></LazyPage> }] },
  { path: "/join/:code", element: <InvitationRoute /> },
  { path: "/e/:code/album", element: <LazyPage><EventAlbumPage /></LazyPage> },
  { path: "/e/:code/export/:photoId", element: <LazyPage><PhotoExportPage /></LazyPage> },
  { path: "/e/:code", element: <LazyPage><EventPage /></LazyPage> },
  { path: "/dashboard", element: <HostRoutes />, children: [
    { index: true, element: <LazyPage><DashboardPage /></LazyPage> },
    { path: "assets", element: <LazyPage><AssetLibrary /></LazyPage> },
    { path: "events/:eventId", element: <LazyPage><ManageEventPage /></LazyPage> },
  ] },
  { path: "*", element: <Placeholder title="Không tìm thấy trang" /> },
]);
