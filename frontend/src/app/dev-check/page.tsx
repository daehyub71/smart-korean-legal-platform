"use client";

import { useState, useCallback } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { streamRequest } from "@/lib/stream";

// 예시 서비스 설명
const EXAMPLES = [
  { label: "위치 기반 배달 앱", desc: "사용자의 GPS 위치를 기반으로 주변 음식점을 검색하고 배달 주문을 처리하는 모바일 애플리케이션. 실시간 배달 추적, 결제 기능 포함." },
  { label: "SNS 서비스", desc: "사용자가 텍스트, 사진, 동영상을 공유하고 다른 사용자를 팔로우할 수 있는 소셜 네트워크 서비스. 댓글, 좋아요, DM 기능 포함. 만 14세 이상 가입 가능." },
  { label: "핀테크 결제 앱", desc: "간편 결제, 송금, 충전 기능을 제공하는 핀테크 앱. 신용카드 연동, 본인인증, 계좌 연결 기능 포함. 소액 대출 서비스도 제공." },
] as const;

// 체크리스트 항목 타입
interface ChecklistItem {
  law_name: string;
  relevance: "high" | "medium" | "low";
  articles: string[];
  summary: string;
  penalty: string;
}

// 관련도 배지 스타일
function getRelevanceBadge(relevance: "high" | "medium" | "low") {
  switch (relevance) {
    case "high":
      return {
        label: "높음",
        className: "bg-red-500/15 text-red-700 dark:text-red-400",
      };
    case "medium":
      return {
        label: "보통",
        className: "bg-yellow-500/15 text-yellow-700 dark:text-yellow-400",
      };
    case "low":
      return {
        label: "낮음",
        className: "bg-green-500/15 text-green-700 dark:text-green-400",
      };
  }
}

export default function DevCheckPage() {
  const [description, setDescription] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [foundLaws, setFoundLaws] = useState<string[]>([]);
  const [checklist, setChecklist] = useState<ChecklistItem[]>([]);
  const [statusMessage, setStatusMessage] = useState("");

  // 분석 시작 (SSE 스트리밍)
  const handleAnalyze = useCallback(async () => {
    if (!description.trim()) return;

    setIsAnalyzing(true);
    setFoundLaws([]);
    setChecklist([]);
    setStatusMessage("서비스 설명을 분석하고 있습니다...");

    await streamRequest(
      "/api/dev-check/analyze",
      { description },
      (event) => {
        if (event.type === "analyzing") {
          setStatusMessage(
            (event.message as string) || "관련 법률을 분석하고 있습니다..."
          );
        } else if (event.type === "law_found") {
          // 법률을 하나씩 추가
          const item = event.data as ChecklistItem;
          setFoundLaws((prev) => [...prev, item.law_name]);
          setChecklist((prev) => [...prev, item]);
          setStatusMessage(`${item.law_name} 발견...`);
        } else if (event.type === "done") {
          setStatusMessage("");
          setIsAnalyzing(false);
        }
      },
      (error) => {
        setStatusMessage(`오류가 발생했습니다: ${error.message}`);
        setIsAnalyzing(false);
      }
    );
  }, [description]);

  // 예시 선택
  const handleExample = useCallback((desc: string) => {
    setDescription(desc);
    setChecklist([]);
    setFoundLaws([]);
    setStatusMessage("");
  }, []);

  // 초기화
  const handleReset = useCallback(() => {
    setDescription("");
    setChecklist([]);
    setFoundLaws([]);
    setStatusMessage("");
    setIsAnalyzing(false);
  }, []);

  return (
    <main className="container mx-auto max-w-4xl p-6">
      <h1 className="text-2xl font-bold mb-2">개발자 법률 체크</h1>
      <p className="text-muted-foreground mb-6">
        서비스 설명을 입력하면 관련 법률 체크리스트를 자동 생성합니다.
      </p>

      {/* 서비스 설명 입력 */}
      <Textarea
        placeholder="서비스 설명을 입력하세요"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        className="min-h-36 mb-4"
        disabled={isAnalyzing}
      />

      {/* 예시 버튼 */}
      <div className="flex flex-wrap gap-2 mb-4">
        <span className="text-sm text-muted-foreground self-center mr-1">
          예시:
        </span>
        {EXAMPLES.map((ex) => (
          <Button
            key={ex.label}
            variant="outline"
            size="sm"
            onClick={() => handleExample(ex.desc)}
            disabled={isAnalyzing}
          >
            {ex.label}
          </Button>
        ))}
      </div>

      {/* 분석/초기화 버튼 */}
      <div className="flex gap-2 mb-6">
        <Button
          size="lg"
          onClick={handleAnalyze}
          disabled={!description.trim() || isAnalyzing}
        >
          {isAnalyzing ? "분석 중..." : "\u{1F50D} 분석하기"}
        </Button>
        {(checklist.length > 0 || isAnalyzing) && (
          <Button variant="outline" size="lg" onClick={handleReset}>
            초기화
          </Button>
        )}
      </div>

      {/* 진행 상태 */}
      {statusMessage && (
        <div className="flex items-center gap-2 text-sm text-muted-foreground mb-4 animate-pulse">
          <span className="inline-block h-2 w-2 rounded-full bg-primary animate-ping" />
          {statusMessage}
        </div>
      )}

      {/* 분석 중: 발견된 법률 목록 (하나씩 나타남) */}
      {isAnalyzing && foundLaws.length > 0 && (
        <div className="mb-4">
          <p className="text-sm font-medium mb-2">발견된 관련 법률:</p>
          <div className="flex flex-wrap gap-2">
            {foundLaws.map((name, idx) => (
              <Badge key={idx} variant="secondary">
                {name}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {/* 결과: 체크리스트 카드 */}
      {checklist.length > 0 && !isAnalyzing && (
        <>
          <Separator className="mb-6" />
          <h2 className="text-lg font-semibold mb-4">
            {"\u{2705}"} 법률 체크리스트 ({checklist.length}건)
          </h2>
          <ScrollArea className="max-h-[600px]">
            <div className="space-y-4 pr-2">
              {checklist.map((item, idx) => {
                const badge = getRelevanceBadge(item.relevance);
                return (
                  <Card key={idx}>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2 text-base">
                        {item.law_name}
                        <span
                          className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                      </CardTitle>
                      <CardDescription>
                        {item.articles.length > 0 && (
                          <span>
                            관련 조항: {item.articles.join(", ")}
                          </span>
                        )}
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2 text-sm">
                        <div>
                          <span className="font-medium">요약:</span>{" "}
                          {item.summary}
                        </div>
                        {item.penalty && (
                          <div className="text-destructive">
                            <span className="font-medium">
                              {"\u26A0\uFE0F"} 위반 시:
                            </span>{" "}
                            {item.penalty}
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </ScrollArea>
        </>
      )}
    </main>
  );
}
