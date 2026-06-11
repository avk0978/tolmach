import { Job, DebugData } from "./types";

const BASE = "/api";

export async function uploadJob(
  file: File,
  sourceLang: string,
  targetLang: string,
  outputFormat: string
): Promise<Job> {
  const form = new FormData();
  form.append("file", file);
  form.append("source_lang", sourceLang);
  form.append("target_lang", targetLang);
  form.append("output_format", outputFormat);

  const res = await fetch(`${BASE}/jobs/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error((await res.json()).error || "Upload failed");
  return res.json();
}

export async function getJob(id: string): Promise<Job> {
  const res = await fetch(`${BASE}/jobs/${id}`);
  if (!res.ok) throw new Error("Job not found");
  return res.json();
}

export async function getWayForPayData(jobId: string): Promise<import("@/components/PaymentForm").WfpData> {
  const res = await fetch(`${BASE}/billing/pay/${jobId}`, { method: "POST" });
  if (!res.ok) throw new Error("Payment init failed");
  return res.json();
}

export async function getJobDebug(id: string, vision = false): Promise<DebugData> {
  const url = vision ? `${BASE}/jobs/${id}/debug?vision=1` : `${BASE}/jobs/${id}/debug`;
  const res = await fetch(url);
  if (!res.ok) throw new Error("Debug data unavailable");
  return res.json();
}

export type PromoResult =
  | { discount_type: "free" }
  | { discount_type: "percent"; discount_percent: number; final_price_cents: number };

export async function updateSkipBlocks(jobId: string, indices: number[]): Promise<void> {
  const res = await fetch(`${BASE}/jobs/${jobId}/skip-blocks`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ skip_block_indices: indices }),
  });
  if (!res.ok) throw new Error("Failed to save skip blocks");
}

export async function startTranslation(jobId: string): Promise<Job> {
  const res = await fetch(`${BASE}/jobs/${jobId}/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  if (!res.ok) throw new Error((await res.json()).error || "Failed to start");
  return res.json();
}

export async function translateTextFree(
  text: string, sourceLang: string, targetLang: string
): Promise<{ translated: string; chars: number }> {
  const res = await fetch(`${BASE}/jobs/translate-text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, source_lang: sourceLang, target_lang: targetLang }),
  });
  const data = await res.json();
  if (!res.ok) throw Object.assign(new Error(data.error || "Translation failed"), data);
  return data;
}

export async function createTextJob(
  text: string, sourceLang: string, targetLang: string
): Promise<Job> {
  const res = await fetch(`${BASE}/jobs/create-text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, source_lang: sourceLang, target_lang: targetLang }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Failed to create job");
  return data;
}

export async function uploadImage(
  file: File, sourceLang: string, targetLang: string
): Promise<Job> {
  const form = new FormData();
  form.append("file", file);
  form.append("source_lang", sourceLang);
  form.append("target_lang", targetLang);
  form.append("output_format", "pdf");
  const res = await fetch(`${BASE}/jobs/upload-image`, { method: "POST", body: form });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Upload failed");
  return data;
}

export async function applyPromo(jobId: string, code: string): Promise<PromoResult> {
  const res = await fetch(`${BASE}/billing/apply-promo/${jobId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Помилка застосування промокоду");
  return data;
}
