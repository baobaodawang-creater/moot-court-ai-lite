import React from "react";

import { cn } from "../../lib/utils";

const variants = {
  primary: "bg-court-accent text-black hover:brightness-110",
  secondary: "bg-slate-700 text-slate-100 hover:bg-slate-600",
  danger: "bg-red-600 text-white hover:bg-red-500",
  ghost: "bg-transparent text-slate-200 hover:bg-slate-700"
};

export function Button({ className, variant = "primary", ...props }) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-xl border border-transparent px-4 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50",
        variants[variant],
        className
      )}
      {...props}
    />
  );
}
