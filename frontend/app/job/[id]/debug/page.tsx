"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getJobDebug } from "@/lib/api";
import { DebugData, DebugBlock } from "@/lib/types";

type Filter = "all" | "translate" | "skip";
type Variant = "v1" | "v4";

function LineTypeBadge({ type }: { type?: string }) {
  if (!type || type === "prose") return null;
  const cls =
    type === "formula"
      ? "bg-orange-100 text-orange-700"
      : "bg-purple-100 text-purple-700";
  return (
    <span className={`text-xs px-1.5 py-0.5 rounded font-mono ${cls}`}>
      {type}
    </span>
  );
}

function BlockCard({ block }: { block: DebugBlock }) {
  const [expanded, setExpanded] = useState(false);
  const isText = block.type === "text";

  return (
    <div
      className={`rounded-xl border-2 p-3 text-sm font-mono ${
        block.will_translate
          ? "border-green-300 bg-green-50"
          : "border-red-200 bg-red-50"
      }`}
    >
      <div className="flex items-start gap-3">
        <span
          className={`shrink-0 inline-flex items-center justify-center w-8 h-8 rounded-lg font-bold text-xs ${
            block.will_translate
              ? "bg-green-500 text-white"
              : "bg-red-400 text-white"
          }`}
        >
          {block.index}
        </span>

        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap gap-2 items-center mb-1">
            <span className="text-gray-500 text-xs">стор. {block.page}</span>
            {!block.will_translate && block.skip_reason && (
              <span className="bg-red-200 text-red-800 text-xs px-2 py-0.5 rounded-full">
                {block.skip_reason}
              </span>
            )}
            {block.will_translate && (
              <span className="bg-green-200 text-green-800 text-xs px-2 py-0.5 rounded-full">
                буде перекладено
              </span>
            )}
            {!isText && (
              <span className="bg-gray-200 text-gray-600 text-xs px-2 py-0.5 rounded-full">
                зображення
              </span>
            )}
          </div>

          {isText && block.full_text && (
            <>
              <p
                className="text-gray-800 text-xs leading-relaxed whitespace-pre-wrap break-words cursor-pointer"
                onClick={() => setExpanded(!expanded)}
                title="Натисніть щоб розгорнути"
              >
                {expanded
                  ? block.full_text
                  : block.full_text.slice(0, 120) +
                    (block.full_text.length > 120 ? "…" : "")}
              </p>

              {expanded && block.lines.length > 0 && (
                <div className="mt-2 border-t border-gray-200 pt-2 space-y-0.5">
                  {block.lines.map((l, i) => (
                    <div key={i} className="flex gap-2 text-xs text-gray-500 items-center">
                      <span className="shrink-0 text-gray-400">L{i + 1}</span>
                      <span className="shrink-0">{l.size}pt</span>
                      {l.bold && <span className="font-bold text-gray-700">B</span>}
                      {l.italic && <span className="italic text-gray-700">I</span>}
                      <LineTypeBadge type={l.line_type} />
                      <span className="truncate text-gray-700">{l.text}</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default function DebugPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<DebugData | null>(null);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [variant, setVariant] = useState<Variant>("v1");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    setData(null);
    getJobDebug(id, variant === "v4")
      .then(setData)
      .catch(() => setError("Не вдалося завантажити дані аналізу"))
      .finally(() => setLoading(false));
  }, [id, variant]);

  if (error) return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center">
      <div className="text-center">
        <p className="text-red-500 mb-4">{error}</p>
        <Link href={`/job/${id}`} className="text-blue-600 hover:underline">← Назад</Link>
      </div>
    </div>
  );

  const filtered = data
    ? data.blocks.filter((b) => {
        if (filter === "translate") return b.will_translate;
        if (filter === "skip") return !b.will_translate;
        return true;
      })
    : [];

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b px-6 py-4 flex items-center gap-4 sticky top-0 z-10">
        <Link href={`/job/${id}`} className="text-blue-600 hover:underline text-sm">
          ← Назад
        </Link>
        <h1 className="font-semibold text-gray-900 truncate flex-1">
          Аналіз блоків{data ? `: ${data.filename}` : ""}
        </h1>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-4">

        {/* Variant switcher */}
        <div className="bg-white rounded-xl p-4 shadow-sm space-y-2">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
            Варіант класифікації
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setVariant("v1")}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                variant === "v1"
                  ? "bg-blue-600 text-white"
                  : "bg-white text-gray-600 hover:bg-gray-100 border"
              }`}
            >
              V1+2 — Unicode + евристики
            </button>
            <button
              onClick={() => setVariant("v4")}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                variant === "v4"
                  ? "bg-indigo-600 text-white"
                  : "bg-white text-gray-600 hover:bg-gray-100 border"
              }`}
            >
              V4 — Vision уточнення
            </button>
          </div>
          {variant === "v4" && (
            <p className="text-xs text-gray-400">
              Claude Vision аналізує кожну сторінку — займає кілька секунд
            </p>
          )}
        </div>

        {loading && (
          <div className="flex items-center justify-center py-12">
            <p className="text-gray-400">
              {variant === "v4" ? "Vision аналізує сторінки…" : "Аналізуємо блоки…"}
            </p>
          </div>
        )}

        {!loading && data && (
          <>
            {/* Summary */}
            <div className="grid grid-cols-3 gap-3">
              <div className="bg-white rounded-xl p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-gray-900">{data.total_blocks}</div>
                <div className="text-xs text-gray-500 mt-1">всього блоків</div>
              </div>
              <div className="bg-green-50 rounded-xl p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-green-700">{data.translatable}</div>
                <div className="text-xs text-green-600 mt-1">буде перекладено</div>
              </div>
              <div className="bg-red-50 rounded-xl p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-red-600">{data.skipped}</div>
                <div className="text-xs text-red-500 mt-1">пропущено</div>
              </div>
            </div>

            {/* PDF downloads */}
            <div className="flex gap-3 flex-wrap">
              <a
                href={`/api/jobs/${id}/highlight-pdf`}
                target="_blank"
                className="inline-block bg-red-600 hover:bg-red-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
              >
                Оригінал з виділенням формул
              </a>
              <a
                href={`/api/jobs/${id}/debug-pdf`}
                target="_blank"
                className="inline-block bg-gray-700 hover:bg-gray-800 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
              >
                Debug PDF
              </a>
            </div>

            {/* Filter tabs */}
            <div className="flex gap-2">
              {(["all", "translate", "skip"] as Filter[]).map((f) => (
                <button
                  key={f}
                  onClick={() => setFilter(f)}
                  className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    filter === f
                      ? "bg-gray-900 text-white"
                      : "bg-white text-gray-600 hover:bg-gray-100 border"
                  }`}
                >
                  {f === "all" && `Всі (${data.total_blocks})`}
                  {f === "translate" && `Переклад (${data.translatable})`}
                  {f === "skip" && `Пропущено (${data.skipped})`}
                </button>
              ))}
            </div>

            {/* Block list */}
            <div className="space-y-2">
              {filtered.map((block) => (
                <BlockCard key={block.index} block={block} />
              ))}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
