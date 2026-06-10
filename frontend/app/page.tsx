import Link from "next/link";
import UploadForm from "@/components/UploadForm";

export default function Home() {
  return (
    <div className="min-h-screen bg-white flex flex-col">
      <nav className="border-b border-slate-100 px-6 py-4">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="font-bold text-indigo-700 text-xl">Толмач</span>
            <span className="text-xs bg-indigo-50 text-indigo-500 px-2 py-0.5 rounded-full">beta</span>
          </div>
          <div className="flex gap-5 text-sm text-slate-500">
            <Link href="/terms" className="hover:text-slate-800 transition-colors">Умови</Link>
            <Link href="/refund" className="hover:text-slate-800 transition-colors">Повернення</Link>
            <Link href="/contact" className="hover:text-slate-800 transition-colors">Контакти</Link>
          </div>
        </div>
      </nav>

      <main className="flex-1 max-w-4xl mx-auto w-full px-6 py-14">
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-slate-900 mb-4 leading-tight tracking-tight">
            Переклад PDF зі збереженням<br />формул та оформлення
          </h1>
          <p className="text-lg text-slate-500 max-w-lg mx-auto leading-relaxed">
            Для викладачів і студентів. Наукові тексти, підручники, статті —
            перекладаємо точно, формули залишаються на місці.
          </p>
        </div>

        <div className="max-w-lg mx-auto mb-14">
          <div className="bg-slate-50 border border-slate-200 rounded-2xl p-8">
            <UploadForm />
          </div>
          <p className="text-center text-xs text-slate-400 mt-3">
            Перші 300 символів перекладу — безкоштовно. Оплата тільки за повний результат.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 max-w-3xl mx-auto">
          {[
            {
              label: "8 мов",
              desc: "Українська, англійська, французька, німецька, іспанська, італійська, турецька, російська",
            },
            {
              label: "Формули та таблиці",
              desc: "Математичні вирази, LaTeX-формули і таблиці залишаються непорушними",
            },
            {
              label: "Платите за результат",
              desc: "Ціна залежить від обсягу. Перед оплатою — безкоштовне превʼю перекладу",
            },
          ].map((f) => (
            <div key={f.label} className="bg-slate-50 border border-slate-100 rounded-xl p-5">
              <div className="font-semibold text-slate-800 mb-1.5">{f.label}</div>
              <div className="text-sm text-slate-500 leading-relaxed">{f.desc}</div>
            </div>
          ))}
        </div>
      </main>

      <footer className="border-t border-slate-100 py-6">
        <div className="max-w-4xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
          <span>Толмач © 2026</span>
          <div className="flex gap-5">
            <Link href="/terms" className="hover:text-slate-600 transition-colors">Умови використання</Link>
            <Link href="/refund" className="hover:text-slate-600 transition-colors">Повернення коштів</Link>
            <Link href="/contact" className="hover:text-slate-600 transition-colors">Контакти</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
