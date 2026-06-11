"use client";
import Link from "next/link";
import { useLang } from "@/lib/lang-context";
import { legalTranslations } from "@/lib/legal-i18n";
import LangSwitcher from "@/components/LangSwitcher";

export default function ContactPage() {
  const { lang, t } = useLang();
  const L = legalTranslations[lang].contact;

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
              <h2 className="font-semibold text-slate-900 mb-3">{L.details_h}</h2>
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 space-y-2">
                <div className="flex gap-3">
                  <span className="text-slate-400 w-36 shrink-0">{L.service_lbl}</span>
                  <span className="font-medium text-slate-800">Толмач</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-36 shrink-0">{L.owner_lbl}</span>
                  <span className="font-medium text-slate-800">ФОП Колпаков А.В.</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-36 shrink-0">{L.address_lbl}</span>
                  <span className="font-medium text-slate-800">м.Київ, вул. Підвисоцького 6-В</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-36 shrink-0">{L.country_lbl}</span>
                  <span className="font-medium text-slate-800">{L.country_val}</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-36 shrink-0">{L.email_lbl}</span>
                  <span className="font-medium text-slate-800">a.v.kolpakov@gmail.com</span>
                </div>
              </div>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.support_h}</h2>
              <p>
                {L.support_p}{" "}
                <span className="font-medium text-slate-800">a.v.kolpakov@gmail.com</span>
              </p>
              <p className="mt-2 text-slate-500">{L.support_time}</p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">{L.complaints_h}</h2>
              <p>{L.complaints_p}</p>
            </section>
          </div>
        </div>
      </main>

      <footer className="py-4 text-center text-xs text-gray-400 space-y-2 pb-6">
        <div>{t.footer}</div>
        <div className="flex justify-center gap-4">
          <Link href="/terms" className="hover:text-gray-600 transition-colors">{t.terms}</Link>
          <Link href="/refund" className="hover:text-gray-600 transition-colors">{t.refund}</Link>
        </div>
      </footer>
    </div>
  );
}
