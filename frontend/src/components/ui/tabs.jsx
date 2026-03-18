import React from "react";

import { cn } from "../../lib/utils";

export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="flex gap-2 rounded-xl bg-slate-900/70 p-1">
      {tabs.map((tab) => (
        <button
          key={tab.value}
          className={cn(
            "flex-1 rounded-lg px-3 py-2 text-xs font-medium transition",
            value === tab.value
              ? "bg-court-accent text-black"
              : "text-slate-300 hover:bg-slate-800"
          )}
          onClick={() => onChange(tab.value)}
          type="button"
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
