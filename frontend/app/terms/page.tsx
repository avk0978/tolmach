"use client";
import Link from "next/link";
import { useLang } from "@/lib/lang-context";
import { legalTranslations } from "@/lib/legal-i18n";
import LangSwitcher from "@/components/LangSwitcher";

export default function TermsPage() {
  const { lang, t } = useLang();
  const L = legalTranslations[lang].terms;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex flex-col">
      <header className="py-5 px-8 flex items-center justify-between max-w-3xl mx-auto w-full">
        <Link href="/" className="text-blue-700 font-bold text-lg hover:opacity-75 transition-opacity">
          {t.back}
        </Link>
        <LangSwitcher />
      </header>

      <main className="flex-1 max-w-3xl mx-auto w-full px-6 pb-10">
        <div
          className="bg-white rounded-2xl shadow-sm p-8 select-none"
          onCopy={(e) => e.preventDefault()}
          onContextMenu={(e) => e.preventDefault()}
        >
          <h1 className="text-2xl font-bold text-slate-900 mb-2">{L.title}</h1>
          <p className="text-xs text-slate-400 mb-8">{L.date}</p>

          <div className="space-y-6 text-sm text-slate-700 leading-relaxed">
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s1_h}</h2>
              <p>{L.s1_p}</p>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s2_h}</h2>
              <p>{L.s2_p}</p>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s3_h}</h2>
              <p>{L.s3_p}</p>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s4_h}</h2>
              <p className="mb-2">{L.s4_p}</p>
              <ul className="list-disc pl-5 space-y-1">
                <li>{L.s4_li1}</li>
                <li>{L.s4_li2}</li>
                <li>{L.s4_li3}</li>
              </ul>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s5_h}</h2>
              <p>{L.s5_p}</p>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s6_h}</h2>
              <p>{L.s6_p}</p>
            </section>
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.s7_h}</h2>
              <p>{L.s7_p}</p>
            </section>
          </div>
        </div>
      </main>

      <footer className="py-4 text-center text-xs text-gray-400 space-y-2 pb-6">
        <div>{t.footer}</div>
        <div className="flex justify-center gap-4">
          <Link href="/refund" className="hover:text-gray-600 transition-colors">{t.refund}</Link>
          <Link href="/contact" className="hover:text-gray-600 transition-colors">{t.contact}</Link>
        </div>
      </footer>
    </div>
  );
}
