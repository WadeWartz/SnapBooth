export function Photo({ src, className = "" }: { src: string; className?: string }) {
  return (
    <div className={`overflow-hidden bg-linear-to-br from-rose-200 to-fuchsia-200 ${className}`}>
      <img src={src} alt="" loading="lazy" onError={(e) => (e.currentTarget.style.display = "none")} className="size-full object-cover" />
    </div>
  );
}
