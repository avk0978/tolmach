"use client";
import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { uploadJob } from "@/lib/api";
import { useLang } from "@/lib/lang-context";
import { getLangs } from "@/lib/i18n";

export default function UploadForm() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [sourceLang, setSourceLang] = useState("AUTO");
  const [targetLang, setTargetLang] = useState("UA");
  const [userPickedTarget, setUserPickedTarget] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const { t, lang } = useLang();
  const langs = getLangs(t);

  useEffect(() => {
    if (!userPickedTarget) setTargetLang(lang);
  }, [lang, userPickedTarget]);
  const targetLangs = Object.entries(langs).filter(([code]) => code !== "AUTO");

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f?.type === "application/pdf") setFile(f);
    else setError(t.only_pdf);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return setError(t.select_file);
    setLoading(true);
    setError("");
    try {
      const job = await uploadJob(file, sourceLang, targetLang, "pdf");
      router.push(`/job/${job.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.upload_error);
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors
          ${dragging ? "border-blue-500 bg-blue-50" : "border-gray-300 hover:border-blue-400 hover:bg-gray-50"}`}
      >
        <input
          ref={fileRef}
          type="file"
          accept=".pdf"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) { setFile(f); setError(""); }
          }}
        />
        <div className="text-4xl mb-3">📄</div>
        {file ? (
          <div>
            <p className="font-semibold text-gray-800">{file.name}</p>
            <p className="text-sm text-gray-500 mt-1">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
          </div>
        ) : (
          <div>
            <p className="text-gray-600 font-medium">{t.drag}</p>
            <p className="text-sm text-gray-400 mt-1">{t.max_size}</p>
          </div>
        )}
      </div>

      {/* Language selectors */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-xs text-gray-500 mb-1">
            {t.source_lbl}
          </label>
          <select
            value={sourceLang}
            onChange={(e) => setSourceLang(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {Object.entries(langs).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-gray-500 mb-1">
            {t.target_lbl}
          </label>
          <select
            value={targetLang}
            onChange={(e) => { setTargetLang(e.target.value); setUserPickedTarget(true); }}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {targetLangs.map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
      </div>

      {error && <p className="text-red-500 text-sm">{error}</p>}

      <button
        type="submit"
        disabled={!file || loading}
        className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white font-semibold py-3 rounded-xl transition-colors"
      >
        {loading ? t.uploading : t.submit}
      </button>

      <p className="text-center text-xs text-gray-400">
        {t.free_note}
      </p>
    </form>
  );
}
