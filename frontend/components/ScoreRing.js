export default function ScoreRing({ value, size = 152, label = "Score" }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const r = (size - 20) / 2;
  const c = 2 * Math.PI * r;
  const gradId = `ring-${label.replace(/[^a-zA-Z0-9]/g, "")}-${size}`;
  return (
    <div className="relative" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${v.toFixed(0)} percent`}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#3b82f6" />
            <stop offset="100%" stopColor="#1e3a8a" />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#dbeafe" strokeWidth="11" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={`url(#${gradId})`}
          strokeWidth="11"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - v / 100)}
          style={{ transition: "stroke-dashoffset .8s ease" }}
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <div className="font-display text-3xl font-extrabold text-ink">{v.toFixed(0)}%</div>
          <div className="text-[11px] font-medium text-muted">{label}</div>
        </div>
      </div>
    </div>
  );
}
