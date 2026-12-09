"use client";

import { FormEvent, useRef, useState } from "react";

type Message = {
  role: "user" | "assistant";
  content: string;
};

const DEFAULT_API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [systemPrompt, setSystemPrompt] = useState(
    "You are TinyGPT Lab Assistant. Answer concisely and clearly."
  );
  const [temperature, setTemperature] = useState(0.7);
  const [apiUrl, setApiUrl] = useState(DEFAULT_API_URL);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;

    const nextMessages: Message[] = [
      ...messages,
      { role: "user", content: trimmed },
    ];
    setMessages([...nextMessages, { role: "assistant", content: "" }]);
    setInput("");
    setError(null);
    setIsLoading(true);

    try {
      const response = await fetch(`${apiUrl}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: nextMessages,
          system_prompt: systemPrompt,
          temperature,
          stream: true,
        }),
      });

      if (!response.ok || !response.body) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let assistantText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const payload = JSON.parse(line.slice(6));
          if (payload.error) {
            throw new Error(payload.error);
          }
          if (payload.content) {
            assistantText += payload.content;
            setMessages([
              ...nextMessages,
              { role: "assistant", content: assistantText },
            ]);
          }
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to connect";
      setError(msg);
      setMessages(nextMessages);
    } finally {
      setIsLoading(false);
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100 md:flex-row">
      {/* Sidebar: Lab Controls */}
      <aside className="w-full border-b border-slate-800 bg-slate-900 p-4 md:w-80 md:border-b-0 md:border-r">
        <h1 className="text-lg font-bold text-emerald-400">
          TinyGPT AI Lab
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Next.js + FastAPI + Ollama (MacBook / Jetson)
        </p>

        <div className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300">
              Backend API URL
            </label>
            <input
              type="text"
              value={apiUrl}
              onChange={(e) => setApiUrl(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-1.5 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300">
              Temperature: {temperature.toFixed(1)}
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.1"
              value={temperature}
              onChange={(e) => setTemperature(parseFloat(e.target.value))}
              className="mt-1 w-full accent-emerald-500"
            />
            <div className="flex justify-between text-[11px] text-slate-500">
              <span>0.0 (แม่นยำ)</span>
              <span>1.0 (สร้างสรรค์)</span>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300">
              System Prompt
            </label>
            <textarea
              rows={4}
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <button
            type="button"
            onClick={() => {
              setMessages([]);
              setError(null);
            }}
            className="w-full rounded-md border border-slate-700 px-3 py-1.5 text-sm text-slate-300 hover:bg-slate-800"
          >
            ล้างประวัติแชต
          </button>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="flex flex-1 flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto p-4 md:p-6">
          {messages.length === 0 && (
            <div className="mt-16 text-center text-sm text-slate-500">
              พิมพ์ข้อความด้านล่างเพื่อทดสอบ Local LLM Streaming API
            </div>
          )}

          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex ${
                m.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              <div
                className={`max-w-2xl whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-emerald-600 text-white"
                    : "border border-slate-800 bg-slate-900 text-slate-100"
                }`}
              >
                {m.content || (isLoading ? "..." : "")}
              </div>
            </div>
          ))}

          {error && (
            <div className="rounded-lg border border-rose-800 bg-rose-950/50 p-3 text-xs text-rose-300">
              Error: {error} (ตรวจสอบว่ารัน FastAPI ที่ {apiUrl} และเปิด Ollama อยู่)
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={handleSubmit}
          className="border-t border-slate-800 bg-slate-900/60 p-4"
        >
          <div className="mx-auto flex max-w-3xl gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="พิมพ์คำถามหรือคำสั่งทดสอบ..."
              disabled={isLoading}
              className="flex-1 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-emerald-500 focus:outline-none disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              {isLoading ? "กำลังตอบ..." : "ส่ง"}
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
