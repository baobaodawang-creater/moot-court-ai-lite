import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import { Card } from "./ui/card";
import { Button } from "./ui/button";

const ROLE_COLORS = {
  plaintiff: "#ef4444",
  defendant: "#3b82f6",
  judge: "#f59e0b",
  human: "#10b981",
};

const STAGE_COLORS = [
  "#6366f1", "#8b5cf6", "#a855f7", "#d946ef",
  "#ec4899", "#f43f5e", "#ef4444", "#f97316",
  "#f59e0b", "#eab308", "#84cc16", "#22c55e",
  "#14b8a6", "#06b6d4",
];

const TOOLTIP_STYLE = {
  contentStyle: { background: "#1e293b", border: "1px solid #334155", borderRadius: 8 },
  itemStyle: { color: "#e2e8f0" },
};

function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return "0 秒";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.round(seconds % 60);
  if (h > 0) return `${h} 时 ${m} 分 ${s} 秒`;
  if (m > 0) return `${m} 分 ${s} 秒`;
  return `${s} 秒`;
}

function renderPieLabel({ name, value }) {
  return `${name} ${value}次`;
}

export default function AnalyticsPanel({ trialId, visible, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchAnalytics = useCallback(async () => {
    if (!trialId) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`/api/trial/${trialId}/analytics`);
      if (!res.ok) throw new Error(`请求失败：${res.status}`);
      setData(await res.json());
    } catch (e) {
      setError(e.message || "加载统计数据失败");
    } finally {
      setLoading(false);
    }
  }, [trialId]);

  useEffect(() => {
    if (visible && trialId) fetchAnalytics();
  }, [visible, trialId, fetchAnalytics]);

  if (!visible) return null;

  const empty = data && data.total_utterances === 0;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <Card className="relative max-h-[90vh] w-full max-w-4xl overflow-y-auto bg-court-panel p-6">
        {/* 头部 */}
        <div className="mb-5 flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-100">庭审数据统计分析</h2>
          <div className="flex gap-2">
            <Button variant="ghost" onClick={fetchAnalytics} disabled={loading}>
              {loading ? "刷新中…" : "刷新"}
            </Button>
            <Button variant="secondary" onClick={onClose}>
              关闭
            </Button>
          </div>
        </div>

        {/* 加载态 */}
        {loading && !data && (
          <p className="py-10 text-center text-slate-400">加载中…</p>
        )}

        {/* 错误 */}
        {error && (
          <p className="mb-4 rounded-lg border border-red-500/40 bg-red-900/30 px-3 py-2 text-sm text-red-200">
            {error}
          </p>
        )}

        {/* 空数据 */}
        {empty && !loading && (
          <p className="py-10 text-center text-slate-500">当前庭审暂无发言数据</p>
        )}

        {/* 图表主体 */}
        {data && !empty && (
          <div className="space-y-6">
            {/* ── 概要指标卡片 ── */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                { label: "发言总次数", value: data.total_utterances },
                { label: "文本总字数", value: data.total_chars.toLocaleString() },
                { label: "Token 总量", value: data.total_tokens.toLocaleString() },
                { label: "庭审总耗时", value: formatDuration(data.total_duration_seconds) },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-xl border border-court-border bg-slate-900 p-3 text-center"
                >
                  <div className="text-xs text-slate-400">{item.label}</div>
                  <div className="mt-1 text-xl font-bold text-slate-100">{item.value}</div>
                </div>
              ))}
            </div>

            {/* ── 角色发言次数饼图 ── */}
            {data.role_stats.length > 0 && (
              <section>
                <h3 className="mb-2 text-sm font-semibold text-court-accent">角色发言次数分布</h3>
                <div className="rounded-xl border border-court-border bg-slate-900 p-4">
                  <ResponsiveContainer width="100%" height={260}>
                    <PieChart>
                      <Pie
                        data={data.role_stats}
                        dataKey="count"
                        nameKey="label"
                        cx="50%"
                        cy="50%"
                        outerRadius={90}
                        label={renderPieLabel}
                      >
                        {data.role_stats.map((entry) => (
                          <Cell key={entry.role} fill={ROLE_COLORS[entry.role] || "#6b7280"} />
                        ))}
                      </Pie>
                      <Tooltip {...TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ color: "#cbd5e1", fontSize: 12 }} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}

            {/* ── 角色字数对比柱状图 ── */}
            {data.role_stats.length > 0 && (
              <section>
                <h3 className="mb-2 text-sm font-semibold text-court-accent">角色字数对比</h3>
                <div className="rounded-xl border border-court-border bg-slate-900 p-4">
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={data.role_stats} margin={{ left: 10, right: 10 }}>
                      <XAxis dataKey="label" tick={{ fill: "#94a3b8", fontSize: 12 }} />
                      <YAxis tick={{ fill: "#94a3b8", fontSize: 12 }} />
                      <Tooltip
                        {...TOOLTIP_STYLE}
                        formatter={(value) => [`${value.toLocaleString()} 字`, "字数"]}
                      />
                      <Bar dataKey="chars" name="字数" radius={[4, 4, 0, 0]}>
                        {data.role_stats.map((entry) => (
                          <Cell key={entry.role} fill={ROLE_COLORS[entry.role] || "#6b7280"} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}

            {/* ── 各阶段 Token 消耗柱状图 ── */}
            {data.stage_stats.length > 0 && (
              <section>
                <h3 className="mb-2 text-sm font-semibold text-court-accent">各阶段 Token 消耗分布</h3>
                <div className="rounded-xl border border-court-border bg-slate-900 p-4">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart
                      data={data.stage_stats}
                      margin={{ left: 10, right: 10, bottom: 40 }}
                    >
                      <XAxis
                        dataKey="label"
                        tick={{ fill: "#94a3b8", fontSize: 11 }}
                        angle={-30}
                        textAnchor="end"
                        interval={0}
                        height={60}
                      />
                      <YAxis tick={{ fill: "#94a3b8", fontSize: 12 }} />
                      <Tooltip
                        {...TOOLTIP_STYLE}
                        formatter={(value) => [`${value.toLocaleString()}`, "Token"]}
                      />
                      <Bar dataKey="tokens" name="Token" radius={[4, 4, 0, 0]}>
                        {data.stage_stats.map((entry, idx) => (
                          <Cell key={entry.stage} fill={STAGE_COLORS[idx % STAGE_COLORS.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
