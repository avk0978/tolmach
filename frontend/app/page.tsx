import UploadForm from "@/components/UploadForm";

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-slate-100 flex flex-col">
      <header className="py-6 px-8 flex items-center justify-between max-w-5xl mx-auto w-full">
        <div className="flex items-center gap-2">
          <span className="text-2xl font-bold text-blue-700">Толмач</span>
          <span className="text-xs bg-blue-100 text-blue-600 px-2 py-0.5 rounded-full font-medium">beta</span>
        </div>
        <p className="text-sm text-gray-500">Перевод PDF документов</p>
      </header>

      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-xl">
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold text-gray-900 mb-3">
              Переведите ваш PDF
            </h1>
            <p className="text-gray-500">
              Загрузите документ — получите 300 символов перевода бесплатно.<br />
              Оплата только за полный перевод.
            </p>
          </div>

          <div className="bg-white rounded-2xl shadow-lg p-8">
            <UploadForm />
          </div>

          <div className="mt-8 grid grid-cols-3 gap-4 text-center">
            {[
              { icon: "🌍", title: "8 языков", desc: "RU, UA, EN, IT, DE, FR, TR, ES" },
              { icon: "✍️", title: "Рукопись + текст", desc: "Читает смешанные документы" },
              { icon: "💳", title: "Платите за результат", desc: "Без подписок" },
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

      <footer className="py-4 text-center text-xs text-gray-400">
        Tolmach © 2026
      </footer>
    </div>
  );
}
