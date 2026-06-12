"use client";
import { useState } from "react";
import UploadForm from "@/components/UploadForm";
import TextTranslateForm from "@/components/TextTranslateForm";
import PhotoUploadForm from "@/components/PhotoUploadForm";
import LangSwitcher from "@/components/LangSwitcher";
import Link from "next/link";
import { useLang } from "@/lib/lang-context";

type Tab = "pdf" | "text" | "photo";

export default function Home() {
  const { t } = useLang();
  const [tab, setTab] = useState<Tab>("pdf");

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex flex-col">
      <header className="py-6 px-8 flex items-center justify-between max-w-5xl mx-auto w-full">
        <span className="text-2xl font-bold text-blue-700">Толмач</span>
        <LangSwitcher />
      </header>

      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-xl">
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold text-gray-900 mb-3">{t.hero_title}</h1>
            <p className="text-gray-500 whitespace-pre-line">{t.hero_desc}</p>
          </div>

          <div className="bg-white rounded-2xl shadow-lg overflow-hidden">
            {/* Tabs */}
            <div className="flex border-b border-gray-100">
              {(["pdf", "text", "photo"] as Tab[]).map((id) => {
                const label = id === "pdf" ? t.tab_pdf : id === "text" ? t.tab_text : t.tab_photo;
                const icon = id === "pdf" ? "📄" : id === "text" ? "✍️" : "📷";
                return (
                  <button
                    key={id}
                    onClick={() => setTab(id)}
                    className={`flex-1 flex items-center justify-center gap-1.5 py-3 text-sm font-medium transition-colors ${
                      tab === id
                        ? "border-b-2 border-blue-600 text-blue-700 bg-blue-50/50"
                        : "text-gray-500 hover:text-gray-700 hover:bg-gray-50"
                    }`}
                  >
                    <span>{icon}</span>
                    <span>{label}</span>
                  </button>
                );
              })}
            </div>

            {/* Form */}
            <div className="p-8">
              {tab === "pdf" && <UploadForm />}
              {tab === "text" && <TextTranslateForm />}
              {tab === "photo" && <PhotoUploadForm />}
            </div>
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
