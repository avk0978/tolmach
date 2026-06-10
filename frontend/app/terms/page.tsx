"use client";
import Link from "next/link";

export default function TermsPage() {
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
          <h1 className="text-2xl font-bold text-slate-900 mb-2">Умови використання</h1>
          <p className="text-xs text-slate-400 mb-8">Редакція від 01.06.2026</p>

          <div className="space-y-6 text-sm text-slate-700 leading-relaxed">
            <section>
              <h2 className="font-semibold text-slate-900 mb-2">1. Загальні положення</h2>
              <p>
                Сервіс «Толмач» (далі — Сервіс) надає послуги автоматичного перекладу PDF-документів
                з використанням технологій штучного інтелекту. Використовуючи Сервіс, ви погоджуєтесь
                з цими Умовами використання.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">2. Опис послуги</h2>
              <p>
                Сервіс приймає PDF-файли, перекладає текстовий вміст між підтримуваними мовами
                (українська, англійська, французька, німецька, іспанська, італійська, турецька,
                російська) та повертає перекладений PDF з максимально збереженим оригінальним
                форматуванням. Переклад здійснюється автоматично без участі людини-перекладача.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">3. Реєстрація та оплата</h2>
              <p>
                Реєстрація не потрібна. Перші 300 символів перекладу надаються безкоштовно як
                превʼю. Повний переклад документа є платним. Вартість розраховується відповідно до
                обсягу тексту та відображається перед підтвердженням замовлення.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">4. Права та обовʼязки користувача</h2>
              <p className="mb-2">
                Завантажуючи файл, ви підтверджуєте, що маєте право на обробку цього документа.
                Забороняється завантаження:
              </p>
              <ul className="list-disc pl-5 space-y-1">
                <li>документів, що містять персональні дані третіх осіб без їхньої згоди;</li>
                <li>матеріалів, захищених авторським правом, без дозволу правовласника;</li>
                <li>незаконного контенту будь-якого характеру.</li>
              </ul>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">5. Обмеження відповідальності</h2>
              <p>
                Сервіс не гарантує абсолютну точність машинного перекладу. Результат призначений
                для ознайомлювальних та навчальних цілей. Для офіційного використання рекомендується
                перевірка перекладу фахівцем. Сервіс не несе відповідальності за будь-які збитки,
                що виникли внаслідок використання перекладеного матеріалу.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">6. Конфіденційність</h2>
              <p>
                Завантажені файли зберігаються виключно для виконання замовлення. Перекладені файли
                доступні для завантаження протягом 24 годин, після чого видаляються з сервера.
                Вміст ваших документів не використовується для навчання моделей або передається
                третім особам.
              </p>
            </section>

            <section>
              <h2 className="font-semibold text-slate-900 mb-2">7. Зміна умов</h2>
              <p>
                Сервіс залишає за собою право змінювати ці Умови. Актуальна версія завжди доступна
                на цій сторінці. Продовження використання Сервісу після внесення змін означає
                прийняття оновлених Умов.
              </p>
            </section>
          </div>
        </div>
      </main>

      <footer className="border-t border-slate-100 py-6">
        <div className="max-w-3xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
          <span>Толмач © 2026</span>
          <div className="flex gap-5">
            <Link href="/refund" className="hover:text-slate-600 transition-colors">Повернення коштів</Link>
            <Link href="/contact" className="hover:text-slate-600 transition-colors">Контакти</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
