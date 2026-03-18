import React from "react";

export function Progress({ value }) {
  return (
    <div className="h-3 w-full rounded-full bg-slate-800">
      <div
        className="h-3 rounded-full bg-gradient-to-r from-court-accent to-yellow-300 transition-all duration-500"
        style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
      />
    </div>
  );
}
