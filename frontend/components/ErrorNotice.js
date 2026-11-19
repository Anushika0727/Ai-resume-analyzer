import { AlertCircle } from "lucide-react";

export default function ErrorNotice({ message }) {
  if (!message) return null;
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-miss-fg/20 bg-miss-bg px-4 py-3 text-sm text-miss-fg">
      <AlertCircle size={18} className="mt-0.5 shrink-0" aria-hidden />
      <span>{message}</span>
    </div>
  );
}
