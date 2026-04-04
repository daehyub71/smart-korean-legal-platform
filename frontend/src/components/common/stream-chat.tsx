"use client";

import { useRef, useState, type FormEvent } from "react";
import { SendIcon } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { streamRequest, type StreamEvent } from "@/lib/stream";

interface StreamChatProps {
  apiPath: string;
  placeholder: string;
}

export default function StreamChat({ apiPath, placeholder }: StreamChatProps) {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const answerRef = useRef<HTMLDivElement>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || loading) return;

    setAnswer("");
    setLoading(true);

    await streamRequest(
      apiPath,
      { query: trimmed },
      (event: StreamEvent) => {
        // 서버가 보내는 텍스트 청크 누적
        const chunk = (event.content ?? event.text ?? "") as string;
        if (chunk) {
          setAnswer((prev) => prev + chunk);
          // 자동 스크롤
          requestAnimationFrame(() => {
            answerRef.current?.scrollTo({
              top: answerRef.current.scrollHeight,
              behavior: "smooth",
            });
          });
        }
      },
      () => {
        setAnswer((prev) =>
          prev
            ? prev + "\n\n[오류가 발생했습니다. 다시 시도해주세요.]"
            : "[오류가 발생했습니다. 다시 시도해주세요.]"
        );
      }
    );

    setLoading(false);
  };

  return (
    <div className="flex flex-col gap-4">
      {/* 입력 폼 */}
      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={placeholder}
          disabled={loading}
          className="flex-1"
        />
        <Button type="submit" size="default" disabled={loading || !query.trim()}>
          <SendIcon className="size-4" />
          <span className="sr-only">전송</span>
        </Button>
      </form>

      {/* 응답 영역 */}
      {(loading || answer) && (
        <div
          ref={answerRef}
          className="max-h-[60vh] overflow-y-auto rounded-lg border bg-muted/30 p-4 text-sm leading-relaxed"
        >
          {answer ? (
            <div className="whitespace-pre-wrap">{answer}</div>
          ) : (
            <LoadingDots />
          )}
        </div>
      )}
    </div>
  );
}

/** 로딩 애니메이션 점 */
function LoadingDots() {
  return (
    <div className="flex items-center gap-1 text-muted-foreground">
      <span className="animate-bounce [animation-delay:0ms]">●</span>
      <span className="animate-bounce [animation-delay:150ms]">●</span>
      <span className="animate-bounce [animation-delay:300ms]">●</span>
    </div>
  );
}
