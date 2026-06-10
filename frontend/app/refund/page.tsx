"use client";
import Link from "next/link";

export default function RefundPage() {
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
          <h1 className="text-2xl font-bold text-slate-900 mb-2">Повернення коштів</h1>
          <p className="text-xs text-slate-400 mb-8">Редакція від 01.06.2026</p>

          <div className="space-y-6 text-sm text-slate-700 leading-relaxed">
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">1. Загальний принцип</h2>
              <p>
                Оплата здійснюється після того, як переклад документа завершено і результат
                доступний для завантаження. Ми дотримуємось принципу «платите за результат»:
                якщо переклад не вдався з технічних причин на нашому боці, кошти повертаються
                в повному обсязі.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">2. Підстави для повернення</h2>
              <p className="mb-2">Повернення коштів можливе у таких випадках:</p>
              <ul className="list-disc pl-5 space-y-1">
                <li>перекладений файл не завантажується або пошкоджений з технічних причин;</li>
                <li>переклад не було виконано через технічну помилку Сервісу;</li>
                <li>оплата була проведена двічі за одне замовлення (помилка платіжної системи).</li>
              </ul>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">3. Випадки, коли повернення не здійснюється</h2>
              <ul className="list-disc pl-5 space-y-1">
                <li>
                  якщо переклад виконано успішно, але результат не задовольняє очікування
                  щодо якості машинного перекладу (це є нормальним обмеженням технології);
                </li>
                <li>якщо файл завантажено та доступний для скачування;</li>
                <li>якщо минуло більше 7 днів з моменту оплати.</li>
              </ul>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">4. Як подати запит на повернення</h2>
              <p>
                Напишіть на електронну адресу{" "}
                <span className="font-medium text-slate-800">a.v.kolpakov@gmail.com</span>{" "}
                із темою «Повернення коштів — [номер замовлення]». Вкажіть опис проблеми.
                Ми розглянемо запит протягом 3 робочих днів.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">5. Терміни повернення</h2>
              <p>
                У разі підтвердження підстав для повернення кошти будуть зараховані на рахунок,
                з якого було здійснено оплату, протягом 5–10 робочих днів залежно від банку.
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
            <Link href="/contact" className="hover:text-slate-600 transition-colors">Контакти</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
