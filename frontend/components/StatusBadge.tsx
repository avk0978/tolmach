import { JobStatus } from "@/lib/types";

const STATUS_CONFIG: Record<JobStatus, { label: string; color: string; icon: string }> = {
  uploaded:        { label: "Завантажено",        color: "bg-gray-100 text-gray-600",     icon: "📤" },
  analyzed:        { label: "Аналізується",      color: "bg-blue-100 text-blue-700",     icon: "🔍" },
  pending_payment: { label: "Очікує оплати",     color: "bg-yellow-100 text-yellow-700", icon: "💳" },
  paid:            { label: "Оплачено",          color: "bg-blue-100 text-blue-700",     icon: "✅" },
  processing:      { label: "Перекладається",    color: "bg-purple-100 text-purple-700", icon: "⚙️" },
  done:            { label: "Готово",            color: "bg-green-100 text-green-700",   icon: "🎉" },
  failed:          { label: "Помилка",           color: "bg-red-100 text-red-700",       icon: "❌" },
  expired:         { label: "Термін вийшов",     color: "bg-gray-100 text-gray-500",     icon: "⏰" },
};

export default function StatusBadge({ status }: { status: JobStatus }) {
  const cfg = STATUS_CONFIG[status];
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium ${cfg.color}`}>
      <span>{cfg.icon}</span>
      {cfg.label}
    </span>
  );
}
