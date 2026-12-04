import { API_BASE_URL } from "./api-config";

export async function downloadOwned(path: string, token: string, filename: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1${path}`, { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
  if (!response.ok) throw new Error("Export unavailable. Refresh your session and retry.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a"); link.href = url; link.download = filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
