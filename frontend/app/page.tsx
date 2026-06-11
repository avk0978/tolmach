"use client";
import UploadForm from "@/components/UploadForm";
import LangSwitcher from "@/components/LangSwitcher";
import Link from "next/link";
import { useLang } from "@/lib/lang-context";

export default function Home() {
  const { t } = useLang();

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex flex-col">
      <header className="py-6 px-8 flex items-center justify-between max-w-5xl mx-auto w-full">
        <div className="flex items-center gap-2">
          <span className="text-2xl font-bold text-blue-700">Толмач</span>
        </div>
        <LangSwitcher />
      </header>

      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-xl">
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold text-gray-900 mb-3">{t.hero_title}</h1>
            <p className="text-gray-500 whitespace-pre-line">{t.hero_desc}</p>
          </div>

          <div className="bg-white rounded-2xl shadow-lg p-8">
            <UploadForm />
          </div>

          <div className="mt-8 grid grid-cols-3 gap-4 text-center">
            {[
              { icon: "🌍", title: t.feat1_t, desc: t.feat1_d },
              { icon: "✍️", title: t.feat2_t, desc: t.feat2_d },
              { icon: "💳", title: t.feat3_t, desc: t.feat3_d },
            ].map((f) => (
              <div key={f.title} className="bg-white rounded-xl p-4 shadow-sm">
                <div className="text-2xl mb-1">{f.icon}</div>
                <div className="text-sm font-semibold text-gray-800">{f.title}</div>
                <div className="text-xs text-gray-500 mt-0.5">{f.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </main>

      <footer className="py-4 text-center text-xs text-gray-400 space-y-2 pb-6">
        <div>{t.footer}</div>
        <div className="flex justify-center gap-4">
          <Link href="/terms" className="hover:text-gray-600 transition-colors">{t.terms}</Link>
          <Link href="/refund" className="hover:text-gray-600 transition-colors">{t.refund}</Link>
          <Link href="/contact" className="hover:text-gray-600 transition-colors">{t.contact}</Link>
        </div>
      </footer>
    </div>
  );
}
