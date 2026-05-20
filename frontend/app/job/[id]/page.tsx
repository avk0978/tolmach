"use client";
import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getJob, getWayForPayData, applyPromo } from "@/lib/api";
import { Job, LANGUAGES } from "@/lib/types";
import StatusBadge from "@/components/StatusBadge";
import PaymentForm, { WfpData } from "@/components/PaymentForm";

const POLLING_STATUSES = new Set(["uploaded", "analyzed", "paid", "processing"]);

export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [wfpData, setWfpData] = useState<WfpData | null>(null);
  const [error, setError] = useState("");
  const [showPromo, setShowPromo] = useState(false);
  const [promoCode, setPromoCode] = useState("");
  const [promoError, setPromoError] = useState("");
  const [promoApplied, setPromoApplied] = useState<{ percent: number } | null>(null);
  const [pollingKey, setPollingKey] = useState(0);

  const fetchJob = useCallback(async () => {
    try {
      const data = await getJob(id);
      setJob(data);
      return data;
    } catch {
      setError("Завдання не знайдено");
    }
  }, [id]);

  useEffect(() => {
    fetchJob();
    const interval = setInterval(async () => {
      const data = await fetchJob();
      if (data && !POLLING_STATUSES.has(data.status)) {
        clearInterval(interval);
      }
    }, 3000);
    return () => clearInterval(interval);
  }, [fetchJob, pollingKey]);

  const handlePay = async () => {
    if (!job) return;
    try {
      const data = await getWayForPayData(job.id);
      setWfpData(data);
    } catch {
      setError("Помилка ініціалізації платежу");
    }
  };

  const handleApplyPromo = async () => {
    if (!job || !promoCode.trim()) return;
    setPromoError("");
    try {
      const result = await applyPromo(job.id, promoCode.trim());
      if (result.discount_type === "free") {
        setPollingKey(k => k + 1);
      } else {
        setPromoApplied({ percent: result.discount_percent });
        fetchJob();
      }
    } catch (err: unknown) {
      setPromoError(err instanceof Error ? err.message : "Помилка");
    }
  };

  if (error) return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center">
      <div className="text-center">
        <p className="text-red-500 text-lg mb-4">{error}</p>
        <Link href="/" className="text-blue-600 hover:underline">← На головну</Link>
      </div>
    </div>
  );

  if (!job) return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center">
      <div className="text-center text-gray-500">
        <div className="text-3xl mb-3 animate-spin">⚙️</div>
        <p>Завантаження...</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100">
      <header className="py-6 px-8 max-w-3xl mx-auto">
        <Link href="/" className="text-blue-700 font-bold text-xl hover:opacity-80">
          ← Толмач
        </Link>
      </header>

      <main className="max-w-3xl mx-auto px-4 pb-16 space-y-6">
        {/* File info */}
        <div className="bg-white rounded-2xl shadow-sm p-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="font-semibold text-gray-900 text-lg truncate max-w-sm">
                {job.original_filename}
              </h1>
              <div className="flex gap-4 mt-2 text-sm text-gray-500">
                <span>📄 {job.page_count} стор.</span>
                <span>🔤 {job.char_count.toLocaleString()} симв.</span>
                {job.is_scanned && <span>🖨️ Скан/OCR</span>}
                <span>
                  {LANGUAGES[job.source_lang] || job.source_lang} → {LANGUAGES[job.target_lang]}
                </span>
              </div>
              <div className="mt-3">
                <Link
                  href={`/job/${job.id}/debug`}
                  className="text-xs text-gray-400 hover:text-blue-600 underline underline-offset-2"
                >
                  Аналіз блоків →
                </Link>
              </div>
            </div>
            <StatusBadge status={job.status} />
          </div>
        </div>

        {/* Processing animation */}
        {POLLING_STATUSES.has(job.status) && (
          <div className="bg-white rounded-2xl shadow-sm p-6 text-center text-gray-500">
            <div className="text-3xl mb-2 animate-pulse">
              {job.status === "processing" ? "⚙️" : "🔍"}
            </div>
            <p>
              {job.status === "processing"
                ? "Перекладаємо документ..."
                : "Аналізуємо документ і готуємо превʼю..."}
            </p>
          </div>
        )}

        {/* Preview */}
        {(job.status === "pending_payment" || job.status === "paid" ||
          job.status === "processing" || job.status === "done") &&
          job.preview_text && (
          <div className="bg-white rounded-2xl shadow-sm p-6 space-y-4">
            <h2 className="font-semibold text-gray-800">
              Превʼю перекладу <span className="text-xs font-normal text-gray-400">(перші 300 символів)</span>
            </h2>
            <blockquote className="border-l-4 border-blue-200 pl-4 text-gray-700 text-sm leading-relaxed italic">
              {job.preview_text}
            </blockquote>
          </div>
        )}

        {/* Payment block */}
        {job.status === "pending_payment" && (
          <div className="bg-white rounded-2xl shadow-sm p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-gray-800">Повний переклад</h2>
              <span className="text-2xl font-bold text-gray-900">
                €{job.price_euros.toFixed(2)}
              </span>
            </div>
            <div className="text-sm text-gray-500">
              {job.char_count.toLocaleString()} символів ·{" "}
              {job.output_format.toUpperCase()} формат
            </div>

            {promoApplied && (
              <p className="text-green-600 text-sm font-medium">
                ✓ Промокод застосовано: знижка {promoApplied.percent}%
              </p>
            )}

            {!wfpData ? (
              <div className="space-y-3">
                <button
                  onClick={handlePay}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-xl transition-colors"
                >
                  Перейти до оплати
                </button>

                {!showPromo ? (
                  <button
                    onClick={() => setShowPromo(true)}
                    className="w-full text-sm text-blue-600 hover:underline"
                  >
                    У мене є промокод
                  </button>
                ) : (
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={promoCode}
                      onChange={(e) => setPromoCode(e.target.value)}
                      placeholder="промокод"
                      className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <button
                      onClick={handleApplyPromo}
                      className="bg-gray-800 hover:bg-gray-900 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
                    >
                      Застосувати
                    </button>
                  </div>
                )}
                {promoError && <p className="text-red-500 text-sm">{promoError}</p>}
              </div>
            ) : (
              <PaymentForm data={wfpData} onApproved={fetchJob} />
            )}
          </div>
        )}

        {/* Done — download */}
        {job.status === "done" && job.download_url && (
          <div className="bg-green-50 border border-green-200 rounded-2xl p-6 text-center space-y-4">
            <div className="text-4xl">🎉</div>
            <h2 className="font-semibold text-green-800 text-lg">Переклад готовий!</h2>
            <a
              href={job.download_url}
              download
              className="inline-block bg-green-600 hover:bg-green-700 text-white font-semibold px-8 py-3 rounded-xl transition-colors"
            >
              Завантажити {job.output_format.toUpperCase()}
            </a>
            <p className="text-xs text-green-600 mt-2">
              Файл доступний 24 години
            </p>
          </div>
        )}

        {/* Failed */}
        {job.status === "failed" && (
          <div className="bg-red-50 border border-red-200 rounded-2xl p-6 text-center">
            <p className="text-red-700 font-medium">Помилка при перекладі</p>
            <Link href="/" className="mt-3 inline-block text-blue-600 hover:underline text-sm">
              Спробувати знову →
            </Link>
          </div>
        )}
      </main>
    </div>
  );
}
