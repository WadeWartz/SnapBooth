import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { fetchEventPhotos, type PhotoItem } from "./api";
import PhotoExportScreen from "./PhotoExportScreen";

interface ExportRouteState {
  photo?: PhotoItem;
  imageData?: string;
}

export default function PhotoExportPage() {
  const { code = "", photoId = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const state = location.state as ExportRouteState | null;
  const statePhoto = state?.photo?.id === photoId ? state.photo : undefined;
  const album = useQuery({
    queryKey: ["event-photos", code],
    queryFn: () => fetchEventPhotos(code),
    enabled: !statePhoto,
  });
  const photo = statePhoto ?? album.data?.find((item) => item.id === photoId && item.status === "approved");

  if (!photo && album.isPending) return <main className="grid min-h-screen place-items-center bg-cream">
    <p role="status">Đang tải ảnh…</p>
  </main>;
  if (!photo) return <main className="grid min-h-screen place-items-center bg-cream p-5 text-plum">
    <section className="max-w-md rounded-3xl bg-white p-7 text-center shadow-sm">
      <h1 className="text-xl font-extrabold">Không mở được ảnh</h1>
      <p className="my-3 text-sm">{album.isError ? "Chưa tải được ảnh do lỗi kết nối." : "Ảnh chưa được duyệt, đã bị gỡ hoặc không tồn tại."}</p>
      {album.isError && <Button variant="outline" onClick={() => void album.refetch()}>Thử lại</Button>}
      <Link to={`/e/${encodeURIComponent(code)}/album`} className="mt-4 block font-bold text-brand">Về album sự kiện</Link>
    </section>
  </main>;

  return <PhotoExportScreen
    imageData={state?.imageData ?? photo.image_url}
    photo={photo}
    code={code}
    onClose={() => navigate(`/e/${encodeURIComponent(code)}`)}
  />;
}
