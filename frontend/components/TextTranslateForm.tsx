"use client";
import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useLang } from "@/lib/lang-context";
import { getLangs, fmt } from "@/lib/i18n";
import { translateTextFree, createTextJob } from "@/lib/api";

const FREE_LIMIT = 5000;

export default function TextTranslateForm() {
  const { t, lang } = useLang();
  const router = useRouter();
  const langs = getLangs(t);

  const [text, setText] = useState("");
  const [sourceLang, setSourceLang] = useState("AUTO");
  const [targetLang, setTargetLang] = useState("UA");
  const [userPickedTarget, setUserPickedTarget] = useState(false);

  useEffect(() => {
    if (!userPickedTarget) setTargetLang(lang);
  }, [lang, userPickedTarget]);
  const [quality, setQuality] = useState<"haiku" | "sonnet">("haiku");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState("");
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const resultRef = useRef<HTMLDivElement>(null);

  const chars = text.length;
  const overLimit = chars > FREE_LIMIT;

  const handleTranslate = async () => {
    if (!text.trim()) { setError(t.text_empty); return; }
    setError("");
    setResult("");
    setLoading(true);

    try {
      if (quality === "sonnet") {
        const job = await createTextJob(text, sourceLang, targetLang);
        router.push(`/job/${job.id}`);
        return;
      }
      // Haiku free path
      const res = await translateTextFree(text, sourceLang, targetLang);
      setResult(res.translated);
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (err: unknown) {
      const e = err as { error?: string };
      if (e?.error === "too_long") {
        setError(t.text_too_long);
      } else {
        setError(err instanceof Error ? err.message : t.upload_error);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(result);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const selectClass = "w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500";

  return (
    <div className="space-y-4">
      {/* Text area with char counter */}
      <div className="relative">
        <textarea
          value={text}
          onChange={e => { setText(e.target.value); setError(""); setResult(""); }}
          placeholder={t.text_placeholder}
          rows={6}
          className={`w-full border rounded-xl px-4 py-3 text-sm text-gray-900 resize-none focus:outline-none focus:ring-2 transition-colors ${
            overLimit
              ? "border-red-300 focus:ring-red-200"
              : "border-gray-200 focus:ring-blue-300"
          }`}
        />
        <div className={`absolute bottom-2 right-3 text-xs tabular-nums ${
          overLimit ? "text-red-500 font-semibold" : "text-gray-400"
        }`}>
          {chars.toLocaleString()} / {FREE_LIMIT.toLocaleString()} {t.text_chars}
        </div>
      </div>

      {/* Language + quality selectors */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t.source_lbl}</label>
          <select value={sourceLang} onChange={e => setSourceLang(e.target.value)} className={selectClass}>
            {Object.entries(langs).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">{t.target_lbl}</label>
          <select value={targetLang} onChange={e => { setTargetLang(e.target.value); setUserPickedTarget(true); }} className={selectClass}>
            {Object.entries(langs).filter(([c]) => c !== "AUTO").map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Quality selector */}
      <div>
        <label className="block text-xs text-gray-500 mb-2">{t.text_quality_label}</label>
        <div className="grid grid-cols-2 gap-2">
          {(["haiku", "sonnet"] as const).map(q => (
            <button
              key={q}
              type="button"
              onClick={() => setQuality(q)}
              className={`text-sm py-2 px-3 rounded-lg border transition-colors ${
                quality === q
                  ? "border-blue-500 bg-blue-50 text-blue-700 font-medium"
                  : "border-gray-200 text-gray-600 hover:border-gray-300"
              }`}
            >
              {q === "haiku" ? t.text_quality_free : t.text_quality_paid}
            </button>
          ))}
        </div>
      </div>

      {/* Free limit note */}
      {quality === "haiku" && (
        <p className="text-xs text-gray-400">{t.text_free_limit}</p>
      )}

      {error && <p className="text-red-500 text-sm">{error}</p>}

      <button
        onClick={handleTranslate}
        disabled={loading || !text.trim() || (quality === "haiku" && overLimit)}
        className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
      >
        {loading ? t.text_translating : t.text_submit}
      </button>

      {/* Result */}
      {result && (
        <div ref={resultRef} className="mt-2 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">{t.text_result}</span>
            <button
              onClick={handleCopy}
              className="text-xs text-blue-600 hover:text-blue-800 transition-colors"
            >
              {copied ? t.text_copied : t.text_copy}
            </button>
          </div>
          <div className="border border-green-200 bg-green-50 rounded-xl px-4 py-3 text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
            {result}
          </div>
        </div>
      )}
    </div>
  );
}
