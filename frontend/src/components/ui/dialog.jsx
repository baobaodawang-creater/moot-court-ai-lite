import React from "react";

import { cn } from "../../lib/utils";

export function Dialog({ open, title, children, onClose }) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className={cn("w-full max-w-xl rounded-2xl border border-court-border bg-court-panel p-4")}> 
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-100">{title}</h3>
          <button
            type="button"
            className="rounded px-2 py-1 text-slate-300 hover:bg-slate-700"
            onClick={onClose}
          >
            关闭
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
