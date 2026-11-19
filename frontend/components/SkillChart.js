"use client";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function SkillChart({ matching = 0, missing = 0, additional = 0 }) {
  const data = [
    { name: "Matching", value: matching, color: "#1f9d68" },
    { name: "Missing", value: missing, color: "#dc4a4a" },
    { name: "Additional", value: additional, color: "#3b82d6" },
  ];
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
          <XAxis dataKey="name" tickLine={false} axisLine={false} />
          <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
          <Tooltip cursor={{ fill: "#f5f3ff" }} />
          <Bar dataKey="value" name="Skills" radius={[8, 8, 0, 0]}>
            {data.map((d) => <Cell key={d.name} fill={d.color} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
