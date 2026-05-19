import { JobStatus } from "@/lib/types";

const STATUS_CONFIG: Record<JobStatus, { label: string; color: string; icon: string }> = {
  uploaded:        { label: "Загружен",          color: "bg-gray-100 text-gray-600",   icon: "📤" },
  analyzed:        { label: "Анализируется",     color: "bg-blue-100 text-blue-700",   icon: "🔍" },
  pending_payment: { label: "Ожидает оплаты",    color: "bg-yellow-100 text-yellow-700", icon: "💳" },
  paid:            { label: "Оплачен",           color: "bg-blue-100 text-blue-700",   icon: "✅" },
  processing:      { label: "Переводится",       color: "bg-purple-100 text-purple-700", icon: "⚙️" },
  done:            { label: "Готов",             color: "bg-green-100 text-green-700", icon: "🎉" },
  failed:          { label: "Ошибка",            color: "bg-red-100 text-red-700",     icon: "❌" },
  expired:         { label: "Истёк срок",        color: "bg-gray-100 text-gray-500",   icon: "⏰" },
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
