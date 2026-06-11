"use client";
import { useLang } from "@/lib/lang-context";
import { LANG_NAMES, Lang } from "@/lib/i18n";

export default function LangSwitcher() {
  const { lang, setLang } = useLang();
  return (
    <select
      value={lang}
      onChange={(e) => setLang(e.target.value as Lang)}
      className="text-sm text-gray-500 bg-transparent border border-gray-200 rounded-lg px-2 py-1 cursor-pointer hover:border-blue-400 focus:outline-none focus:ring-2 focus:ring-blue-400"
    >
      {(Object.entries(LANG_NAMES) as [Lang, string][]).map(([code, name]) => (
        <option key={code} value={code}>{name}</option>
      ))}
    </select>
  );
}
