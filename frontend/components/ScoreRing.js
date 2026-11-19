export default function ScoreRing({ value, size = 168, label = "Overall match" }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const r = (size - 20) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${v.toFixed(0)} percent`}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#9b82f5" />
            <stop offset="100%" stopColor="#3b3bd1" />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#ede9fe" strokeWidth="12" />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none" stroke="url(#ring)" strokeWidth="12"
          strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)}
          style={{ transition: "stroke-dashoffset .8s ease" }}
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <div className="font-display text-4xl font-extrabold">{v.toFixed(0)}%</div>
          <div className="text-xs text-muted">{label}</div>
        </div>
      </div>
    </div>
  );
}
