"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { streamRequest } from "@/lib/stream";
import type { LawResult, PrecedentResult } from "@/types";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";

// === 메시지 타입 ===
interface Message {
  role: "user" | "assistant";
  content: string;
}

// === 소스 타입 ===
interface Sources {
  laws: LawResult[];
  precedents: PrecedentResult[];
}

export default function CounselPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sources, setSources] = useState<Sources>({ laws: [], precedents: [] });
  const [statusText, setStatusText] = useState("");
  const [showDone, setShowDone] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // 메시지 영역 자동 스크롤
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // 질문 전송
  const handleSubmit = useCallback(async () => {
    const question = input.trim();
    if (!question || isLoading) return;

    setInput("");
    setIsLoading(true);
    setStatusText("");
    setShowDone(false);
    setSources({ laws: [], precedents: [] });

    // 사용자 메시지 추가
    const userMessage: Message = { role: "user", content: question };
    setMessages((prev) => [...prev, userMessage]);

    // 어시스턴트 메시지 (스트리밍으로 채워짐)
    setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

    await streamRequest(
      "/api/counsel",
      { question },
      (event) => {
        switch (event.type) {
          case "searching":
            setStatusText("검색 중...");
            break;
          case "sources":
            setSources({
              laws: (event.laws as LawResult[]) || [],
              precedents: (event.precedents as PrecedentResult[]) || [],
            });
            setStatusText("");
            break;
          case "answer_chunk": {
            const chunk = event.text as string;
            setMessages((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              if (last && last.role === "assistant") {
                updated[updated.length - 1] = {
                  ...last,
                  content: last.content + chunk,
                };
              }
              return updated;
            });
            break;
          }
          case "done":
            setShowDone(true);
            break;
        }
      },
      (error) => {
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && last.role === "assistant") {
            updated[updated.length - 1] = {
              ...last,
              content: `오류가 발생했습니다: ${error.message}`,
            };
          }
          return updated;
        });
      }
    );

    setIsLoading(false);
  }, [input, isLoading]);

  // Enter 키로 전송 (Shift+Enter는 줄바꿈)
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const hasSources = sources.laws.length > 0 || sources.precedents.length > 0;

  return (
    <main className="container mx-auto flex h-[calc(100vh-2rem)] max-w-7xl flex-col gap-4 p-4 md:p-6">
      {/* 면책 배너 */}
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
        <strong>안내:</strong> AI 법률 상담은 참고 목적이며, 법적 효력이 있는
        전문 법률 자문을 대체하지 않습니다. 중요한 법률 문제는 반드시 변호사와
        상담하세요.
      </div>

      <div className="flex min-h-0 flex-1 gap-4">
        {/* 채팅 영역 */}
        <div className="flex flex-1 flex-col">
          {/* 메시지 표시 영역 */}
          <ScrollArea className="flex-1 rounded-lg border p-4">
            <div className="flex flex-col gap-4">
              {messages.length === 0 && (
                <div className="flex flex-1 flex-col items-center justify-center py-20 text-center text-muted-foreground">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="48"
                    height="48"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="mb-4 opacity-50"
                  >
                    <path d="M12 6V2H8" />
                    <path d="m8 18-4 4V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2Z" />
                    <path d="M2 12h2" />
                    <path d="M9 11v2" />
                    <path d="M15 11v2" />
                    <path d="M20 12h2" />
                  </svg>
                  <p className="text-lg font-medium">AI 법률 상담</p>
                  <p className="mt-1 text-sm">
                    법률 질문을 입력하면 관련 법령과 판례를 기반으로 답변합니다.
                  </p>
                </div>
              )}

              {messages.map((msg, i) => (
                <div
                  key={i}
                  className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[80%] rounded-xl px-4 py-3 text-sm leading-relaxed ${
                      msg.role === "user"
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted text-foreground"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  </div>
                </div>
              ))}

              {/* 로딩 상태 */}
              {isLoading && statusText && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <span className="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                  {statusText}
                </div>
              )}

              {/* 완료 면책조항 */}
              {showDone && (
                <div className="mt-2 rounded-md border border-muted bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
                  위 답변은 AI가 생성한 참고 정보이며, 법적 자문이 아닙니다.
                  정확한 판단을 위해 전문 변호사에게 상담하시기 바랍니다.
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </ScrollArea>

          {/* 입력 영역 */}
          <div className="mt-3 flex gap-2">
            <Textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="법률 질문을 입력하세요... (Shift+Enter로 줄바꿈)"
              disabled={isLoading}
              className="min-h-12 max-h-32 resize-none"
            />
            <Button
              onClick={handleSubmit}
              disabled={isLoading || !input.trim()}
              className="shrink-0 self-end"
              size="lg"
            >
              {isLoading ? (
                <span className="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
              ) : (
                "질문하기"
              )}
            </Button>
          </div>
        </div>

        {/* 소스 패널 (데스크톱) */}
        {hasSources && (
          <aside className="hidden w-80 shrink-0 md:block">
            <ScrollArea className="h-full rounded-lg border p-4">
              <h2 className="mb-3 text-sm font-semibold">참조 자료</h2>

              {/* 법령 */}
              {sources.laws.length > 0 && (
                <div className="mb-4">
                  <h3 className="mb-2 text-xs font-medium text-muted-foreground">
                    관련 법령
                  </h3>
                  <div className="flex flex-col gap-2">
                    {sources.laws.map((law) => (
                      <Card key={law.law_id} size="sm">
                        <CardHeader>
                          <CardTitle className="text-xs">
                            {law.law_name}
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                            <Badge variant="secondary">{law.law_type}</Badge>
                            {law.article_no && (
                              <span>제{law.article_no}조</span>
                            )}
                          </div>
                          {law.content && (
                            <p className="mt-1.5 line-clamp-3 text-xs text-muted-foreground">
                              {law.content}
                            </p>
                          )}
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                </div>
              )}

              {sources.laws.length > 0 && sources.precedents.length > 0 && (
                <Separator className="my-3" />
              )}

              {/* 판례 */}
              {sources.precedents.length > 0 && (
                <div>
                  <h3 className="mb-2 text-xs font-medium text-muted-foreground">
                    관련 판례
                  </h3>
                  <div className="flex flex-col gap-2">
                    {sources.precedents.map((p) => (
                      <Card key={p.case_id} size="sm">
                        <CardHeader>
                          <CardTitle className="text-xs">
                            {p.case_name}
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
                            <Badge variant="outline">{p.court}</Badge>
                            <span>{p.date}</span>
                          </div>
                          {p.summary && (
                            <p className="mt-1.5 line-clamp-3 text-xs text-muted-foreground">
                              {p.summary}
                            </p>
                          )}
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                </div>
              )}
            </ScrollArea>
          </aside>
        )}
      </div>

      {/* 모바일 소스 패널 */}
      {hasSources && (
        <details className="rounded-lg border p-3 md:hidden">
          <summary className="cursor-pointer text-sm font-semibold">
            참조 자료 ({sources.laws.length + sources.precedents.length}건)
          </summary>
          <div className="mt-3 flex flex-col gap-2">
            {sources.laws.map((law) => (
              <Card key={law.law_id} size="sm">
                <CardHeader>
                  <CardTitle className="text-xs">{law.law_name}</CardTitle>
                </CardHeader>
                <CardContent>
                  <Badge variant="secondary">{law.law_type}</Badge>
                  {law.article_no && (
                    <span className="ml-1.5 text-xs text-muted-foreground">
                      제{law.article_no}조
                    </span>
                  )}
                </CardContent>
              </Card>
            ))}
            {sources.precedents.map((p) => (
              <Card key={p.case_id} size="sm">
                <CardHeader>
                  <CardTitle className="text-xs">{p.case_name}</CardTitle>
                </CardHeader>
                <CardContent>
                  <Badge variant="outline">{p.court}</Badge>
                  <span className="ml-1.5 text-xs text-muted-foreground">
                    {p.date}
                  </span>
                </CardContent>
              </Card>
            ))}
          </div>
        </details>
      )}
    </main>
  );
}
