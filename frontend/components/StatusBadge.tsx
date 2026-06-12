"use client";
import { JobStatus } from "@/lib/types";
import { useLang } from "@/lib/lang-context";
import { T } from "@/lib/i18n";

const STATUS_COLORS: Record<JobStatus, { color: string; icon: string }> = {
  uploaded:        { color: "bg-gray-100 text-gray-600",     icon: "📤" },
  analyzed:        { color: "bg-blue-100 text-blue-700",     icon: "🔍" },
  pending_payment: { color: "bg-green-100 text-green-700",  icon: "💳" },
  paid:            { color: "bg-blue-100 text-blue-700",     icon: "✅" },
  processing:      { color: "bg-purple-100 text-purple-700", icon: "⚙️" },
  done:            { color: "bg-green-100 text-green-700",   icon: "🎉" },
  failed:          { color: "bg-red-100 text-red-700",       icon: "❌" },
  expired:         { color: "bg-gray-100 text-gray-500",     icon: "⏰" },
};

function getLabel(status: JobStatus, t: T): string {
  const map: Record<JobStatus, string> = {
    uploaded:        t.st_uploaded,
    analyzed:        t.st_analyzed,
    pending_payment: t.st_pending,
    paid:            t.st_paid,
    processing:      t.st_processing,
    done:            t.st_done,
    failed:          t.st_failed,
    expired:         t.st_expired,
  };
  return map[status];
}

export default function StatusBadge({ status }: { status: JobStatus }) {
  const { t } = useLang();
  const cfg = STATUS_COLORS[status];
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-medium text-center ${cfg.color}`}>
      <span>{cfg.icon}</span>
      {getLabel(status, t)}
    </span>
  );
}
