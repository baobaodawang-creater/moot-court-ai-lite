import React from "react";

import { Card } from "./ui/card";

export default function InfoPanel({ status, utterances, presenterMode, isMobile = false }) {
  const counts = utterances.reduce(
    (acc, item) => {
      if (item.role in acc) acc[item.role] += 1;
      return acc;
    },
    { plaintiff: 0, defendant: 0, judge: 0, human: 0 }
  );

  const tokenTotal = utterances.reduce((sum, item) => sum + (item.token_count || item.content?.length || 0), 0);

  return (
    <Card className={`flex flex-col overflow-hidden ${isMobile ? 'h-auto' : 'h-[58vh] lg:h-[64vh]'}`}>
      <div className="border-b border-court-border px-4 py-3 text-sm font-semibold text-slate-200">
        📊 信息面板
      </div>
      <div className="space-y-5 p-4 text-sm text-slate-200">
        <section>
          <div className="mb-2 text-xs font-semibold tracking-wide text-court-accent">当前阶段</div>
          <div className="rounded-xl border border-court-border bg-slate-900 p-3">
            <div className="text-sm font-semibold text-slate-100">{status?.label || "等待初始化"}</div>
            {presenterMode ? null : <div className="mt-1 text-xs text-slate-400">状态：{status?.stage || "-"}</div>}
          </div>
        </section>

        <section>
          <div className="mb-2 text-xs font-semibold tracking-wide text-court-accent">发言统计</div>
          <ul className="space-y-2">
            <li>🔴 原告：{counts.plaintiff} 次</li>
            <li>🔵 被告：{counts.defendant} 次</li>
            <li>⚖️ 法官：{counts.judge} 次</li>
            <li>🧑 人工：{counts.human} 次</li>
          </ul>
        </section>

        <section>
          <div className="mb-2 text-xs font-semibold tracking-wide text-court-accent">进度与消耗</div>
          <div className="space-y-1 text-xs text-slate-300">
            <div>
              进度：{status?.progress?.current || 0}/{status?.progress?.total || 14}
            </div>
            <div>完成度：{status?.progress?.percent || 0}%</div>
            {presenterMode ? null : <div>文本总量：{tokenTotal}</div>}
          </div>
        </section>
      </div>
    </Card>
  );
}
