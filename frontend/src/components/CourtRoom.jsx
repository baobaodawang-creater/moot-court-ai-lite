import React, { useEffect, useRef } from "react";

import { Card } from "./ui/card";
import SpeechBubble from "./SpeechBubble";

export default function CourtRoom({ utterances, streamingIndex, isMobile = false }) {
  const containerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;
    containerRef.current.scrollTop = containerRef.current.scrollHeight;
  }, [utterances]);

  return (
    <Card className={`flex flex-col overflow-hidden ${isMobile ? 'h-[calc(100vh-280px)] mb-24' : 'h-[58vh] lg:h-[64vh]'}`}>
      <div className="border-b border-court-border px-4 py-3 text-sm font-semibold text-slate-200">
        🏛️ 庭审直播区
      </div>
      <div ref={containerRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {utterances.length === 0 ? (
          <div className="rounded-xl border border-dashed border-court-border p-6 text-sm text-slate-400">
            庭审尚未开始，点击下方“下一步”启动第一轮发言。
          </div>
        ) : (
          utterances.map((item, idx) => (
            <SpeechBubble key={item.local_id || item.id || `${item.role}-${idx}`} item={item} streaming={streamingIndex === idx} />
          ))
        )}
      </div>
    </Card>
  );
}
