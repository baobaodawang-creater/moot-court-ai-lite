import React from "react";

import { Card } from "./ui/card";
import { Tabs } from "./ui/tabs";
import { Button } from "./ui/button";

const TAB_OPTIONS = [
  { label: "案件概况", value: "overview" },
  { label: "原告证据", value: "plaintiff" },
  { label: "被告证据", value: "defendant" }
];

export default function CasePanel({
  cases,
  selectedCase,
  onCaseChange,
  tab,
  onTabChange,
  caseDetail,
  onOpenImport,
  presenterMode,
  isMobile = false
}) {
  return (
    <Card className={`flex flex-col overflow-hidden ${isMobile ? 'h-auto max-h-[50vh]' : 'h-[58vh] lg:h-[64vh]'}`}>
      <div className="space-y-3 border-b border-court-border px-4 py-3">
        <div className="flex items-center justify-between">
          <div className="text-sm font-semibold text-slate-200">卷宗区</div>
          {presenterMode ? null : (
            <Button variant="secondary" className="px-3 py-1 text-xs" onClick={onOpenImport}>
              📂 导入案卷
            </Button>
          )}
        </div>
        <select
          className="w-full rounded-lg border border-court-border bg-slate-900 px-3 py-2 text-sm text-slate-100"
          value={selectedCase || ""}
          onChange={(event) => onCaseChange(event.target.value)}
        >
          {cases.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
        <Tabs tabs={TAB_OPTIONS} value={tab} onChange={onTabChange} />
      </div>

      <div className="flex-1 overflow-y-auto p-4 text-sm leading-7 text-slate-200">
        {tab === "overview" ? (
          <div className="space-y-4 whitespace-pre-wrap">
            <section>
              <h4 className="mb-2 text-xs font-semibold tracking-wide text-court-accent">案件信息</h4>
              <p>{caseDetail?.case_info || "暂无案件信息"}</p>
            </section>
            <section>
              <h4 className="mb-2 text-xs font-semibold tracking-wide text-court-accent">原告主张</h4>
              <p>{caseDetail?.plaintiff_facts || "暂无"}</p>
            </section>
            <section>
              <h4 className="mb-2 text-xs font-semibold tracking-wide text-court-accent">被告主张</h4>
              <p>{caseDetail?.defendant_facts || "暂无"}</p>
            </section>
          </div>
        ) : null}

        {tab === "plaintiff" ? (
          <div className="space-y-3">
            {(caseDetail?.plaintiff_evidence || []).map((item) => (
              <article key={item.id} className="rounded-xl border border-red-500/30 bg-red-950/20 p-3">
                <h5 className="mb-2 text-sm font-semibold text-red-200">{item.id}</h5>
                <p className="whitespace-pre-wrap text-xs text-slate-200">{item.content}</p>
              </article>
            ))}
          </div>
        ) : null}

        {tab === "defendant" ? (
          <div className="space-y-3">
            {(caseDetail?.defendant_evidence || []).map((item) => (
              <article key={item.id} className="rounded-xl border border-blue-500/30 bg-blue-950/20 p-3">
                <h5 className="mb-2 text-sm font-semibold text-blue-200">{item.id}</h5>
                <p className="whitespace-pre-wrap text-xs text-slate-200">{item.content}</p>
              </article>
            ))}
          </div>
        ) : null}
      </div>
    </Card>
  );
}
