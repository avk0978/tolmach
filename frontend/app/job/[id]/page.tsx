"use client";
import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getJob, getWayForPayData, applyPromo, getJobDebug, updateSkipBlocks } from "@/lib/api";
import { Job, LANGUAGES, DebugBlock } from "@/lib/types";
import StatusBadge from "@/components/StatusBadge";
import PaymentForm, { WfpData } from "@/components/PaymentForm";
import LangSwitcher from "@/components/LangSwitcher";
import { useLang } from "@/lib/lang-context";
import { getLangs, fmt } from "@/lib/i18n";

const POLLING_STATUSES = new Set(["uploaded", "analyzed", "paid", "processing"]);

function TextResultCard({ text }: { text: string }) {
  const { t } = useLang();
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <div className="bg-green-50 border border-green-100 rounded-2xl p-6 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-green-800">{t.done_title}</h2>
        <button onClick={handleCopy} className="text-sm text-blue-600 hover:text-blue-800 transition-colors">
          {copied ? t.text_copied : t.text_copy}
        </button>
      </div>
      <div className="bg-white border border-green-100 rounded-xl p-4 text-sm text-gray-700 whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto">
        {text}
      </div>
    </div>
  );
}

export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [pollingKey, setPollingKey] = useState(0);
  const [progress, setProgress] = useState(0);

  const [skipOpen, setSkipOpen] = useState(false);
  const [debugBlocks, setDebugBlocks] = useState<DebugBlock[] | null>(null);
  const [loadingBlocks, setLoadingBlocks] = useState(false);
  const [skipIndices, setSkipIndices] = useState<number[]>([]);
  const [skipSaved, setSkipSaved] = useState(false);
  const [skipSaving, setSkipSaving] = useState(false);

  const [promoCode, setPromoCode] = useState("");
  const [promoLoading, setPromoLoading] = useState(false);
  const [promoError, setPromoError] = useState("");
  const [promoMsg, setPromoMsg] = useState("");
  const [promoFree, setPromoFree] = useState(false);
  const [promoPrice, setPromoPrice] = useState<number | null>(null);
  const [wfpData, setWfpData] = useState<WfpData | null>(null);
  const [payLoading, setPayLoading] = useState(false);

  const { t } = useLang();
  const langs = getLangs(t);

  const fetchJob = useCallback(async () => {
    try {
      const data = await getJob(id);
      setJob(data);
      return data;
    } catch {
      setError(t.task_not_found);
    }
  }, [id, t.task_not_found]);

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

  const handleApplyPromo = async () => {
    if (!job || !promoCode.trim()) return;
    setPromoLoading(true);
    setPromoError("");
    setPromoMsg("");
    try {
      const result = await applyPromo(job.id, promoCode.trim());
      if (result.discount_type === "free") {
        setPromoFree(true);
        setPromoMsg(t.promo_free);
        setPollingKey(k => k + 1);
      } else {
        setPromoPrice(result.final_price_cents / 100);
        setPromoMsg(fmt(t.promo_discount, { n: String(result.discount_percent) }));
      }
    } catch (err: unknown) {
      setPromoError(err instanceof Error ? err.message : "Error");
    } finally {
      setPromoLoading(false);
    }
  };

  const handlePay = async () => {
    if (!job) return;
    setPayLoading(true);
    try {
      await updateSkipBlocks(job.id, skipIndices);
      const data = await getWayForPayData(job.id);
      setWfpData(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.start_error);
    } finally {
      setPayLoading(false);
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
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex items-center justify-center">
      <div className="text-center">
        <p className="text-red-500 text-lg mb-4">{error}</p>
        <Link href="/" className="text-blue-600 hover:underline text-sm">{t.to_main}</Link>
      </div>
    </div>
  );

  if (!job) return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex items-center justify-center">
      <div className="text-gray-400 text-sm">{t.loading}</div>
    </div>
  );

  const displayPrice = promoPrice ?? job.price_euros;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100">
      <header className="py-5 px-8 flex items-center justify-between max-w-3xl mx-auto">
        <Link href="/" className="text-blue-700 font-bold text-lg hover:opacity-75 transition-opacity">
          {t.back}
        </Link>
        <LangSwitcher />
      </header>

      <main className="max-w-3xl mx-auto px-4 pb-12 space-y-4">
        {/* File info */}
        <div className="bg-white rounded-2xl shadow-sm p-6">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="font-semibold text-gray-900 truncate">
                {job.original_filename}
              </h1>
              <div className="flex flex-wrap gap-3 mt-2 text-xs text-gray-500">
                <span>{job.page_count} {t.pages}</span>
                <span>{job.char_count.toLocaleString()} {t.chars_unit}</span>
                {job.is_scanned && <span>{t.scanned}</span>}
                <span>
                  {langs[job.source_lang] || LANGUAGES[job.source_lang] || job.source_lang}
                  {" → "}
                  {langs[job.target_lang] || LANGUAGES[job.target_lang] || job.target_lang}
                </span>
              </div>
              <div className="mt-2">
                <Link
                  href={`/job/${job.id}/debug`}
                  className="text-xs text-gray-400 hover:text-blue-600 underline underline-offset-2"
                >
                  {t.debug_link}
                </Link>
              </div>
            </div>
            <StatusBadge status={job.status} />
          </div>
        </div>

        {/* Progress bar — processing */}
        {job.status === "processing" && (
          <div className="bg-white rounded-2xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm font-medium text-gray-700">{t.translating}</span>
              <span className="text-sm font-semibold text-blue-600 tabular-nums">
                {Math.round(progress)}%
              </span>
            </div>
            <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 rounded-full transition-all duration-500 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}

        {/* Analyzing */}
        {(job.status === "uploaded" || job.status === "analyzed" || job.status === "paid") && (
          <div className="bg-white rounded-2xl shadow-sm p-6 text-sm text-gray-500">
            {t.analyzing}
          </div>
        )}

        {/* Preview */}
        {(job.status === "pending_payment" || job.status === "paid" ||
          job.status === "processing" || job.status === "done") &&
          job.preview_text && (
          <div className="bg-white rounded-2xl shadow-sm p-6 space-y-3">
            <div className="text-sm font-medium text-gray-700">
              {t.preview_title}{" "}
              <span className="font-normal text-gray-400">{t.preview_chars}</span>
            </div>
            <blockquote className="border-l-4 border-blue-200 pl-4 text-gray-600 text-sm leading-relaxed italic">
              {job.preview_text}
            </blockquote>
          </div>
        )}

        {/* Skip blocks */}
        {job.status === "pending_payment" && (
          <div className="bg-white rounded-2xl shadow-sm p-6 space-y-3">
            <button
              onClick={handleToggleSkipSection}
              className="w-full flex items-center justify-between text-sm font-medium text-gray-700 hover:text-gray-900"
            >
              <span>
                {t.block_settings}{" "}
                <span className="font-normal text-gray-400">{t.optional}</span>
              </span>
              <span className="text-gray-400 text-xs">{skipOpen ? "▲" : "▼"}</span>
            </button>

            {skipOpen && (
              <div className="space-y-3 pt-1">
                <p className="text-xs text-gray-500">
                  {t.skip_hint}
                </p>
                {loadingBlocks ? (
                  <p className="text-sm text-gray-400">{t.loading_blocks}</p>
                ) : !debugBlocks || debugBlocks.length === 0 ? (
                  <p className="text-sm text-gray-400">{t.no_blocks}</p>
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
                                ? "border-red-200 bg-red-50 text-gray-700"
                                : "border-gray-100 hover:border-gray-300 bg-gray-50 text-gray-600"
                            }`}
                          >
                            <input type="checkbox" checked={skipped} readOnly className="mt-0.5 shrink-0" />
                            <div className="min-w-0">
                              <div className="text-xs text-gray-400 mb-0.5">
                                {t.block_lbl}{block.index} · {t.page_lbl} {block.page}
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
                      className={`w-full text-sm font-medium py-2 rounded-xl transition-colors ${
                        skipSaved
                          ? "bg-green-50 text-green-700 border border-green-200"
                          : "bg-gray-800 hover:bg-gray-900 text-white"
                      }`}
                    >
                      {skipSaving
                        ? t.saving
                        : skipSaved
                        ? fmt(t.saved_n, { n: skipIndices.length })
                        : skipIndices.length > 0
                        ? fmt(t.skip_n, { n: skipIndices.length })
                        : t.save_none}
                    </button>
                  </>
                )}
              </div>
            )}
          </div>
        )}

        {/* Free promo applied — shown persistently until translation completes */}
        {promoFree && job.status !== "done" && (
          <div className="bg-white rounded-2xl shadow-sm p-6">
            <div className="rounded-xl border border-green-200 bg-green-50 p-4 flex items-center gap-3">
              <span className="text-2xl">🎉</span>
              <p className="text-green-800 text-sm font-medium">
                {fmt(t.promo_free, { euros: job.price_euros.toFixed(2) })}
              </p>
            </div>
          </div>
        )}

        {/* Payment section — only when pending_payment and no free promo */}
        {job.status === "pending_payment" && !promoFree && (
          <div className="bg-white rounded-2xl shadow-sm p-6 space-y-4">
            <div>
              <div className="font-medium text-gray-800 mb-1">{t.start_title}</div>
              <div className="text-sm text-gray-500">
                {fmt(t.cost, {
                  euros: displayPrice.toFixed(2),
                  chars: job.char_count.toLocaleString(),
                })}
              </div>
            </div>

            {/* Promo code — amber box */}
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-800">
                <span>🏷️</span>
                <span>{t.promo_title}</span>
              </div>
              <input
                value={promoCode}
                onChange={e => { setPromoCode(e.target.value); setPromoError(""); setPromoMsg(""); }}
                onKeyDown={e => e.key === "Enter" && handleApplyPromo()}
                placeholder={t.promo_placeholder}
                className="w-full border border-amber-200 bg-white rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-amber-300"
              />
              <button
                onClick={handleApplyPromo}
                disabled={promoLoading || !promoCode.trim()}
                className="w-full bg-amber-600 hover:bg-amber-700 disabled:bg-gray-200 disabled:text-gray-400 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
              >
                {t.promo_apply}
              </button>
              {promoError && <p className="text-red-500 text-xs">{promoError}</p>}
              {promoMsg && <p className="text-green-700 text-xs font-medium">{promoMsg}</p>}
            </div>

            {/* Pay button or WayForPay widget */}
            {wfpData ? (
              <PaymentForm data={wfpData} onApproved={() => setPollingKey(k => k + 1)} />
            ) : (
              <button
                onClick={handlePay}
                disabled={payLoading}
                className="w-full bg-green-600 hover:bg-green-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
              >
                {payLoading ? t.pay_loading_wfp : t.pay_btn}
              </button>
            )}
          </div>
        )}

        {/* Done — PDF/image: download button */}
        {job.status === "done" && job.download_url && (
          <div className="bg-green-50 border border-green-100 rounded-2xl p-6 text-center space-y-4">
            <h2 className="font-semibold text-green-800">{t.done_title}</h2>
            <a
              href={job.download_url}
              download
              className="inline-block bg-green-600 hover:bg-green-700 text-white font-semibold px-8 py-3 rounded-xl transition-colors"
            >
              {fmt(t.download, { fmt: job.output_format.toUpperCase() })}
            </a>
            <p className="text-xs text-green-600">{t.download_note}</p>
          </div>
        )}

        {/* Done — text job: show translated text inline */}
        {job.status === "done" && job.job_type === "text" && job.translated_text && (
          <TextResultCard text={job.translated_text} />
        )}

        {/* Failed */}
        {job.status === "failed" && (
          <div className="bg-red-50 border border-red-100 rounded-2xl p-6 text-center">
            <p className="text-red-700 font-medium mb-3">{t.error_title}</p>
            <Link href="/" className="text-blue-600 hover:underline text-sm">
              {t.retry}
            </Link>
          </div>
        )}
      </main>
    </div>
  );
}
