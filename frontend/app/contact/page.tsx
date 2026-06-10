"use client";
import Link from "next/link";

export default function ContactPage() {
  return (
    <div className="min-h-screen bg-white flex flex-col">
      <nav className="border-b border-slate-100 px-6 py-4">
        <div className="max-w-3xl mx-auto">
          <Link href="/" className="text-indigo-700 font-bold text-lg hover:opacity-75 transition-opacity">
            ← Толмач
          </Link>
        </div>
      </nav>

      <main className="flex-1 max-w-3xl mx-auto w-full px-6 py-10">
        <div
          className="select-none"
          onCopy={(e) => e.preventDefault()}
          onContextMenu={(e) => e.preventDefault()}
        >
          <h1 className="text-2xl font-bold text-slate-900 mb-2">Контактна інформація</h1>
          <p className="text-xs text-slate-400 mb-8">Редакція від 01.06.2026</p>

          <div className="space-y-6 text-sm text-slate-700 leading-relaxed">
            <section>
              <h2 className="font-semibold text-slate-900 mb-3">Реквізити</h2>
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 space-y-2">
                <div className="flex gap-3">
                  <span className="text-slate-400 w-32 shrink-0">Назва сервісу</span>
                  <span className="font-medium text-slate-800">Толмач</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-32 shrink-0">Власник</span>
                  <span className="font-medium text-slate-800">Фізична особа — підприємець</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-32 shrink-0">Країна</span>
                  <span className="font-medium text-slate-800">Україна</span>
                </div>
                <div className="flex gap-3">
                  <span className="text-slate-400 w-32 shrink-0">Електронна пошта</span>
                  <span className="font-medium text-slate-800">a.v.kolpakov@gmail.com</span>
                </div>
              </div>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">Звʼязок з підтримкою</h2>
              <p>
                З усіх питань щодо роботи Сервісу, якості перекладу, оплати або повернення коштів
                звертайтесь електронною поштою:{" "}
                <span className="font-medium text-slate-800">a.v.kolpakov@gmail.com</span>
              </p>
              <p className="mt-2 text-slate-500">
                Час відповіді — до 2 робочих днів.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">Скарги та спори</h2>
              <p>
                Якщо ваше звернення не було вирішено протягом 10 робочих днів, ви маєте право
                звернутися до відповідних органів захисту прав споживачів відповідно до
                законодавства України.
              </p>
            </section>
          </div>
        </div>
      </main>

      <footer className="border-t border-slate-100 py-6">
        <div className="max-w-3xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
          <span>Толмач © 2026</span>
          <div className="flex gap-5">
            <Link href="/terms" className="hover:text-slate-600 transition-colors">Умови використання</Link>
            <Link href="/refund" className="hover:text-slate-600 transition-colors">Повернення коштів</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
