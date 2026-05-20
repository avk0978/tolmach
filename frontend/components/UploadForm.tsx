"use client";
import { useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { uploadJob } from "@/lib/api";
import { LANGUAGES, TARGET_LANGUAGES } from "@/lib/types";

export default function UploadForm() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [sourceLang, setSourceLang] = useState("AUTO");
  const [targetLang, setTargetLang] = useState("RU");
  const [outputFormat, setOutputFormat] = useState("docx");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f?.type === "application/pdf") setFile(f);
    else setError("Тільки PDF файли");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return setError("Виберіть файл");
    setLoading(true);
    setError("");
    try {
      const job = await uploadJob(file, sourceLang, targetLang, outputFormat);
      router.push(`/job/${job.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Помилка завантаження");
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
            <p className="text-gray-600 font-medium">Перетягніть PDF або натисніть для вибору</p>
            <p className="text-sm text-gray-400 mt-1">Максимум 50 MB</p>
          </div>
        )}
      </div>

      {/* Language selectors */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Мова оригіналу
          </label>
          <select
            value={sourceLang}
            onChange={(e) => setSourceLang(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {Object.entries(LANGUAGES).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Перекласти на
          </label>
          <select
            value={targetLang}
            onChange={(e) => setTargetLang(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {TARGET_LANGUAGES.map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Output format */}
      <div className="flex gap-4">
        {["docx", "pdf"].map((fmt) => (
          <label key={fmt} className="flex items-center gap-2 cursor-pointer">
            <input
              type="radio"
              value={fmt}
              checked={outputFormat === fmt}
              onChange={() => setOutputFormat(fmt)}
              className="accent-blue-600"
            />
            <span className="text-sm font-medium text-gray-700 uppercase">{fmt}</span>
          </label>
        ))}
      </div>

      {error && <p className="text-red-500 text-sm">{error}</p>}

      <button
        type="submit"
        disabled={!file || loading}
        className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white font-semibold py-3 rounded-xl transition-colors"
      >
        {loading ? "Завантажуємо..." : "Завантажити та перевірити переклад"}
      </button>

      <p className="text-center text-xs text-gray-400">
        Перші 300 символів перекладаються безкоштовно — оцініть якість
      </p>
    </form>
  );
}
