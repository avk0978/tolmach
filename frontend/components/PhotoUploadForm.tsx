"use client";
import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useLang } from "@/lib/lang-context";
import { getLangs } from "@/lib/i18n";
import { uploadImage } from "@/lib/api";

const ALLOWED = ["image/jpeg", "image/png", "image/webp", "image/gif"];

export default function PhotoUploadForm() {
  const { t, lang } = useLang();
  const router = useRouter();
  const langs = getLangs(t);
  const inputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [sourceLang, setSourceLang] = useState("AUTO");
  const [targetLang, setTargetLang] = useState("UA");
  const [userPickedTarget, setUserPickedTarget] = useState(false);

  useEffect(() => {
    if (!userPickedTarget) setTargetLang(lang);
  }, [lang, userPickedTarget]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleFile = (f: File) => {
    if (!ALLOWED.includes(f.type)) { setError(t.photo_only); return; }
    setFile(f);
    setError("");
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  };

  const handleUpload = async () => {
    if (!file) { setError(t.select_file); return; }
    setLoading(true);
    setError("");
    try {
      const job = await uploadImage(file, sourceLang, targetLang);
      router.push(`/job/${job.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.upload_error);
      setLoading(false);
    }
  };

  const selectClass = "w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500";

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        onClick={() => inputRef.current?.click()}
        onDrop={handleDrop}
        onDragOver={e => e.preventDefault()}
        className="border-2 border-dashed border-gray-200 rounded-xl px-4 py-8 text-center cursor-pointer hover:border-blue-300 transition-colors"
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          className="hidden"
          onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f); }}
        />
        {file ? (
          <div className="space-y-1">
            <div className="text-2xl">🖼️</div>
            <div className="text-sm font-medium text-gray-800">{file.name}</div>
            <div className="text-xs text-gray-400">{(file.size / 1024).toFixed(0)} KB</div>
          </div>
        ) : (
          <div className="space-y-1">
            <div className="text-3xl text-gray-300">📷</div>
            <div className="text-sm text-gray-500">{t.drag}</div>
            <div className="text-xs text-gray-400">{t.photo_hint}</div>
          </div>
        )}
      </div>

      {/* Language selectors */}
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

      {error && <p className="text-red-500 text-sm">{error}</p>}

      <button
        onClick={handleUpload}
        disabled={loading || !file}
        className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
      >
        {loading ? t.uploading : t.photo_submit}
      </button>
    </div>
  );
}
