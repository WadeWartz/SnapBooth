import { Camera } from "lucide-react";
import { Link } from "react-router-dom";

export function Logo({ className = "" }: { className?: string }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2 text-lg font-extrabold ${className}`}>
      <span className="grid size-8 place-items-center rounded-lg bg-brand text-white">
        <Camera className="size-4" />
      </span>
      SnapBooth
    </Link>
  );
}
