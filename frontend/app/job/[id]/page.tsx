"use client";
import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getJob, startTranslation, getJobDebug, updateSkipBlocks } from "@/lib/api";
import { Job, LANGUAGES, DebugBlock } from "@/lib/types";
import StatusBadge from "@/components/StatusBadge";

const POLLING_STATUSES = new Set(["uploaded", "analyzed", "paid", "processing"]);

export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  const [pollingKey, setPollingKey] = useState(0);
  const [progress, setProgress] = useState(0);

  const [skipOpen, setSkipOpen] = useState(false);
  const [debugBlocks, setDebugBlocks] = useState<DebugBlock[] | null>(null);
  const [loadingBlocks, setLoadingBlocks] = useState(false);
  const [skipIndices, setSkipIndices] = useState<number[]>([]);
  const [skipSaved, setSkipSaved] = useState(false);
  const [skipSaving, setSkipSaving] = useState(false);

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

  // Simulated progress bar — asymptotically approaches 95%, snaps to 100 on done
  useEffect(() => {
    if (job?.status === "processing") {
      const timer = setInterval(() => {
        setProgress(p => Math.min(95, p + (95 - p) * 0.015));
      }, 500);
      return () => clearInterval(timer);
    }
    if (job?.status === "done") {
      setProgress(100);
    } else {
      setProgress(0);
    }
  }, [job?.status]);

  const handleStart = async () => {
    if (!job || starting) return;
    setStarting(true);
    try {
      // Always sync current skip selection before starting — user may have selected
      // blocks without explicitly clicking "Зберегти".
      await updateSkipBlocks(job.id, skipIndices);
      await startTranslation(job.id);
      setPollingKey(k => k + 1);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Помилка запуску");
    } finally {
      setStarting(false);
    }
  };

  const handleToggleSkipSection = async () => {
    if (skipOpen) {
      setSkipOpen(false);
      return;
    }
    setSkipOpen(true);
    if (!debugBlocks && !loadingBlocks && job) {
      setLoadingBlocks(true);
      try {
        const data = await getJobDebug(job.id);
        const translatable = data.blocks.filter(b => b.will_translate);
        setDebugBlocks(translatable);
        if (job.skip_block_indices?.length) {
          setSkipIndices(job.skip_block_indices);
        }
      } catch {
        setDebugBlocks([]);
      } finally {
        setLoadingBlocks(false);
      }
    }
  };

  const toggleBlock = (index: number) => {
    setSkipIndices(prev =>
      prev.includes(index) ? prev.filter(i => i !== index) : [...prev, index]
    );
    setSkipSaved(false);
  };

  const handleSaveSkipBlocks = async () => {
    if (!job) return;
    setSkipSaving(true);
    try {
      await updateSkipBlocks(job.id, skipIndices);
      setSkipSaved(true);
    } catch {
      // ignore
    } finally {
      setSkipSaving(false);
    }
  };

  if (error) return (
    <div className="min-h-screen bg-white flex items-center justify-center">
      <div className="text-center">
        <p className="text-red-500 text-lg mb-4">{error}</p>
        <Link href="/" className="text-indigo-600 hover:underline text-sm">← На головну</Link>
      </div>
    </div>
  );

  if (!job) return (
    <div className="min-h-screen bg-white flex items-center justify-center">
      <div className="text-slate-400 text-sm">Завантаження...</div>
    </div>
  );

  return (
    <div className="min-h-screen bg-white">
      <nav className="border-b border-slate-100 px-6 py-4">
        <div className="max-w-2xl mx-auto">
          <Link href="/" className="text-indigo-700 font-bold text-lg hover:opacity-75 transition-opacity">
            ← Толмач
          </Link>
        </div>
      </nav>

      <main className="max-w-2xl mx-auto px-4 py-8 space-y-4">
        {/* File info */}
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-5">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="font-semibold text-slate-900 truncate">
                {job.original_filename}
              </h1>
              <div className="flex flex-wrap gap-3 mt-2 text-xs text-slate-500">
                <span>{job.page_count} стор.</span>
                <span>{job.char_count.toLocaleString()} симв.</span>
                {job.is_scanned && <span>Скан / OCR</span>}
                <span>{LANGUAGES[job.source_lang] || job.source_lang} → {LANGUAGES[job.target_lang]}</span>
              </div>
              <div className="mt-2">
                <Link
                  href={`/job/${job.id}/debug`}
                  className="text-xs text-slate-400 hover:text-indigo-600 underline underline-offset-2"
                >
                  Аналіз блоків →
                </Link>
              </div>
            </div>
            <StatusBadge status={job.status} />
          </div>
        </div>

        {/* Progress bar — processing */}
        {job.status === "processing" && (
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm font-medium text-slate-700">Перекладаємо документ...</span>
              <span className="text-sm font-semibold text-indigo-600 tabular-nums">
                {Math.round(progress)}%
              </span>
            </div>
            <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-indigo-500 rounded-full transition-all duration-500 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}

        {/* Analyzing */}
        {(job.status === "uploaded" || job.status === "analyzed" || job.status === "paid") && (
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 text-sm text-slate-500">
            Аналізуємо документ і готуємо превʼю...
          </div>
        )}

        {/* Preview */}
        {(job.status === "pending_payment" || job.status === "paid" ||
          job.status === "processing" || job.status === "done") &&
          job.preview_text && (
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 space-y-3">
            <div className="text-sm font-medium text-slate-700">
              Превʼю перекладу{" "}
              <span className="font-normal text-slate-400">(перші 300 символів)</span>
            </div>
            <blockquote className="border-l-4 border-indigo-200 pl-4 text-slate-600 text-sm leading-relaxed italic">
              {job.preview_text}
            </blockquote>
          </div>
        )}

        {/* Skip blocks */}
        {job.status === "pending_payment" && (
          <div className="border border-slate-200 rounded-xl p-5 space-y-3">
            <button
              onClick={handleToggleSkipSection}
              className="w-full flex items-center justify-between text-sm font-medium text-slate-700 hover:text-slate-900"
            >
              <span>
                Налаштування блоків{" "}
                <span className="font-normal text-slate-400">(необов'язково)</span>
              </span>
              <span className="text-slate-400 text-xs">{skipOpen ? "▲" : "▼"}</span>
            </button>

            {skipOpen && (
              <div className="space-y-3 pt-1">
                <p className="text-xs text-slate-500">
                  Відмітьте блоки, які <strong>НЕ потрібно перекладати</strong> (формули, назви, тощо):
                </p>
                {loadingBlocks ? (
                  <p className="text-sm text-slate-400">Завантаження блоків...</p>
                ) : !debugBlocks || debugBlocks.length === 0 ? (
                  <p className="text-sm text-slate-400">Блоки не знайдено.</p>
                ) : (
                  <>
                    <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
                      {debugBlocks.map(block => {
                        const skipped = skipIndices.includes(block.index);
                        return (
                          <div
                            key={block.index}
                            onClick={() => toggleBlock(block.index)}
                            className={`flex items-start gap-3 px-3 py-2 rounded-lg border cursor-pointer transition-colors select-none text-sm ${
                              skipped
                                ? "border-red-200 bg-red-50 text-slate-700"
                                : "border-slate-100 hover:border-slate-300 bg-slate-50 text-slate-600"
                            }`}
                          >
                            <input type="checkbox" checked={skipped} readOnly className="mt-0.5 shrink-0" />
                            <div className="min-w-0">
                              <div className="text-xs text-slate-400 mb-0.5">
                                Блок #{block.index} · стор. {block.page}
                              </div>
                              <div className="line-clamp-2">{block.full_text?.slice(0, 120) || "—"}</div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    <button
                      onClick={handleSaveSkipBlocks}
                      disabled={skipSaving}
                      className={`w-full text-sm font-medium py-2 rounded-lg transition-colors ${
                        skipSaved
                          ? "bg-green-50 text-green-700 border border-green-200"
                          : "bg-slate-800 hover:bg-slate-900 text-white"
                      }`}
                    >
                      {skipSaving
                        ? "Зберігаємо..."
                        : skipSaved
                        ? `✓ Збережено (пропустити ${skipIndices.length})`
                        : skipIndices.length > 0
                        ? `Зберегти (пропустити ${skipIndices.length})`
                        : "Зберегти"}
                    </button>
                  </>
                )}
              </div>
            )}
          </div>
        )}

        {/* Start translation */}
        {job.status === "pending_payment" && (
          <div className="border border-slate-200 rounded-xl p-5 space-y-4">
            <div>
              <div className="font-medium text-slate-800 mb-1">Запустити переклад</div>
              <div className="text-sm text-slate-500">
                Вартість:{" "}
                <span className="font-semibold text-slate-800">
                  {job.price_euros.toFixed(2)} €
                </span>
                {" "}за {job.char_count.toLocaleString()} символів
              </div>
            </div>
            <button
              onClick={handleStart}
              disabled={starting}
              className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
            >
              {starting ? "Запускаємо..." : "Перекласти"}
            </button>
          </div>
        )}

        {/* Done */}
        {job.status === "done" && job.download_url && (
          <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-center space-y-4">
            <h2 className="font-semibold text-green-800">Переклад готовий</h2>
            <a
              href={job.download_url}
              download
              className="inline-block bg-green-600 hover:bg-green-700 text-white font-semibold px-8 py-3 rounded-xl transition-colors"
            >
              Завантажити {job.output_format.toUpperCase()}
            </a>
            <p className="text-xs text-green-600">Файл доступний 24 години</p>
          </div>
        )}

        {/* Failed */}
        {job.status === "failed" && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-5 text-center">
            <p className="text-red-700 font-medium mb-3">Помилка при перекладі</p>
            <Link href="/" className="text-indigo-600 hover:underline text-sm">
              Спробувати знову →
            </Link>
          </div>
        )}
      </main>
    </div>
  );
}
