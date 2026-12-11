import { saveAs } from "file-saver";

function isIOSDevice(): boolean {
  if (typeof navigator === "undefined") return false;
  return (
    /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)
  );
}

export async function dataUrlToBlob(dataUrl: string): Promise<Blob> {
  const response = await fetch(dataUrl);
  return response.blob();
}

/**
 * Download an image blob across desktop and iOS/mobile browsers.
 * On iOS (including in-app browsers where `<a download>` is ignored), uses the Web Share API
 * so users can tap "Save Image" directly to Photos, falling back to `saveAs` / new tab.
 */
export async function downloadImageBlob(
  blob: Blob,
  filename: string,
): Promise<"shared" | "downloaded" | "opened" | "cancelled"> {
  const mime = blob.type || (filename.endsWith(".jpg") || filename.endsWith(".jpeg") ? "image/jpeg" : "image/png");
  const file = new File([blob], filename, { type: mime });

  if (isIOSDevice() && typeof navigator !== "undefined" && typeof navigator.share === "function") {
    try {
      if (!navigator.canShare || navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: filename });
        return "shared";
      }
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return "cancelled";
      }
    }
  }

  if (isIOSDevice()) {
    const objectUrl = URL.createObjectURL(blob);
    const opened = window.open(objectUrl, "_blank", "noopener,noreferrer");
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
    if (opened) return "opened";
  }

  saveAs(blob, filename);
  return "downloaded";
}

export async function downloadImageDataUrl(
  dataUrl: string,
  filename: string,
): Promise<"shared" | "downloaded" | "opened" | "cancelled"> {
  const blob = await dataUrlToBlob(dataUrl);
  return downloadImageBlob(blob, filename);
}
