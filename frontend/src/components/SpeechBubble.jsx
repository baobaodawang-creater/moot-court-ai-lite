import React from "react";

import { Card } from "./ui/card";
import { cn } from "../lib/utils";

const roleConfig = {
  plaintiff: {
    icon: "🔴",
    title: "原告律师",
    accent: "border-l-red-500",
    text: "text-red-200"
  },
  defendant: {
    icon: "🔵",
    title: "被告律师",
    accent: "border-l-blue-500",
    text: "text-blue-200"
  },
  judge: {
    icon: "⚖️",
    title: "法官",
    accent: "border-l-yellow-500",
    text: "text-yellow-100"
  },
  human: {
    icon: "🧑",
    title: "人工接管",
    accent: "border-l-emerald-500",
    text: "text-emerald-100"
  }
};

export default function SpeechBubble({ item, streaming }) {
  const isRiskReport = item.kind === "risk_report" || item.stage === "RISK_REPORT";
  const cfg = roleConfig[item.role] || roleConfig.human;

  return (
    <Card
      className={cn(
        "animate-fade-up border-l-4 px-4 py-3",
        isRiskReport ? "border-l-yellow-400 border-yellow-500/60 bg-yellow-950/20" : cfg.accent
      )}
    >
      <div className="mb-2 flex items-center justify-between">
        <div className={cn("text-sm font-semibold", isRiskReport ? "text-yellow-200" : cfg.text)}>
          {isRiskReport ? "📊 诉讼风险推演报告" : `${cfg.icon} ${cfg.title}`}
        </div>
        <div className="text-xs text-slate-400">{item.stage_label || item.stage}</div>
      </div>
      <div className="whitespace-pre-wrap text-sm leading-7 text-slate-100">
        {item.content}
        {streaming ? <span className="ml-1 inline-block h-4 w-2 animate-blink bg-slate-100 align-middle" /> : null}
      </div>
    </Card>
  );
}
