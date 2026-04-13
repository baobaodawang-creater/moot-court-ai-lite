import { useCallback, useEffect, useRef, useState } from "react";

function parseEventBlock(block) {
  const lines = block.split("\n");
  let event = "message";
  const dataLines = [];

  for (const line of lines) {
    if (line.startsWith("event:")) {
      event = line.replace("event:", "").trim();
    }
    if (line.startsWith("data:")) {
      dataLines.push(line.replace("data:", "").trim());
    }
  }

  let data = {};
  const dataText = dataLines.join("\n");
  if (dataText) {
    try {
      data = JSON.parse(dataText);
    } catch {
      data = { raw: dataText };
    }
  }

  return { event, data };
}

export function useSSE() {
  const abortRef = useRef(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const isStreamingRef = useRef(false);

  const stop = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    isStreamingRef.current = false;
    setIsStreaming(false);
  }, []);

  const runStream = useCallback(async ({ url, onStageInfo, onToken, onDone, onError }) => {
    if (!url) return;
    if (isStreamingRef.current) return;

    isStreamingRef.current = true;
    const controller = new AbortController();
    abortRef.current = controller;
    setIsStreaming(true);

    try {
      const response = await fetch(url, {
        method: "GET",
        signal: controller.signal,
        headers: {
          Accept: "text/event-stream"
        }
      });

      if (!response.ok || !response.body) {
        throw new Error(`请求失败：${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";

        for (const block of blocks) {
          if (!block.trim()) continue;
          const parsed = parseEventBlock(block);

          if (parsed.event === "stage_info") onStageInfo?.(parsed.data);
          if (parsed.event === "token") onToken?.(parsed.data);
          if (parsed.event === "done") onDone?.(parsed.data);
          if (parsed.event === "error") onError?.(parsed.data);
        }
      }
    } catch (error) {
      if (error.name !== "AbortError") {
        onError?.({ message: error.message || "SSE 连接失败" });
      }
    } finally {
      isStreamingRef.current = false;
      setIsStreaming(false);
      abortRef.current = null;
    }
  }, []);

  const runNextStep = useCallback(async ({ trialId, onStageInfo, onToken, onDone, onError }) => {
    if (!trialId) return;
    await runStream({
      url: `/api/trial/${trialId}/next`,
      onStageInfo,
      onToken,
      onDone,
      onError
    });
  }, [runStream]);

  useEffect(() => stop, [stop]);

  return {
    isStreaming,
    runStream,
    runNextStep,
    stop
  };
}
