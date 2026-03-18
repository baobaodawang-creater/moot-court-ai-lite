import React from "react";

import { cn } from "../../lib/utils";

export function Card({ className, ...props }) {
  return (
    <section
      className={cn(
        "rounded-2xl border border-court-border bg-court-panel/95 shadow-panel backdrop-blur",
        className
      )}
      {...props}
    />
  );
}
