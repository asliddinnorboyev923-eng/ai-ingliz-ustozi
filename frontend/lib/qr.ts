import { getToken } from "./api";

/** QR rasm o'qituvchi tokeni bilan himoyalangan — shuning uchun blob sifatida yuklab olamiz. */
export async function fetchQrObjectUrl(classId: string | number): Promise<string> {
  const res = await fetch(`/api/teacher/classes/${classId}/qr.svg`, {
    headers: { Authorization: `Token ${getToken() ?? ""}` },
  });
  if (!res.ok) throw new Error("QR kodni yuklab bo'lmadi");
  return URL.createObjectURL(await res.blob());
}
