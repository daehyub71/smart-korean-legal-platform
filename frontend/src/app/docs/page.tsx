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
import { Textarea } from "@/components/ui/textarea";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { streamRequest } from "@/lib/stream";
import { apiFetch } from "@/lib/api";

// 문서 유형 정의
const DOC_TYPES = [
  {
    id: "proof_of_content",
    label: "내용증명",
    emoji: "\u{1F4E8}",
    desc: "상대방에게 사실관계를 공식 통보",
  },
  {
    id: "complaint",
    label: "고소장",
    emoji: "\u{1F6A8}",
    desc: "형사 범죄에 대한 고소 문서",
  },
  {
    id: "objection",
    label: "이의신청서",
    emoji: "\u{270B}",
    desc: "행정처분 등에 대한 이의 제기",
  },
  {
    id: "petition",
    label: "진정서",
    emoji: "\u{1F4DD}",
    desc: "기관에 사실관계 진정 및 조사 요청",
  },
  {
    id: "plea",
    label: "탄원서",
    emoji: "\u{1F64F}",
    desc: "선처 또는 감경을 요청하는 문서",
  },
  {
    id: "contract_review",
    label: "계약서 검토 의견서",
    emoji: "\u{1F4CB}",
    desc: "계약서의 법률적 검토 의견 작성",
  },
] as const;

type DocType = (typeof DOC_TYPES)[number]["id"];

export default function DocsPage() {
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [selectedType, setSelectedType] = useState<DocType | null>(null);
  const [situation, setSituation] = useState("");
  const [markdown, setMarkdown] = useState("");
  const [docId, setDocId] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  // 문서 유형 선택
  const handleSelectType = useCallback((typeId: DocType) => {
    setSelectedType(typeId);
    setStep(2);
    setMarkdown("");
    setDocId(null);
  }, []);

  // 문서 생성 (SSE 스트리밍)
  const handleGenerate = useCallback(async () => {
    if (!selectedType || !situation.trim()) return;

    setIsGenerating(true);
    setMarkdown("");
    setDocId(null);
    setStatusMessage("관련 법령을 조사하고 있습니다...");
    setStep(3);

    await streamRequest(
      "/api/docs/generate",
      { doc_type: selectedType, situation },
      (event) => {
        if (event.type === "researching") {
          setStatusMessage(
            (event.message as string) || "관련 법령을 조사하고 있습니다..."
          );
        } else if (event.type === "draft_chunk") {
          setMarkdown((prev) => prev + (event.content as string));
          setStatusMessage("문서를 작성하고 있습니다...");
        } else if (event.type === "done") {
          setDocId(event.doc_id as string);
          setStatusMessage("");
          setIsGenerating(false);
        }
      },
      (error) => {
        setStatusMessage(`오류가 발생했습니다: ${error.message}`);
        setIsGenerating(false);
      }
    );
  }, [selectedType, situation]);

  // 문서 다운로드
  const handleDownload = useCallback(
    async (format: "hwp" | "pdf" | "md") => {
      if (!docId) return;
      try {
        const blob = await apiFetch<Blob>(
          `/api/docs/download/${docId}?format=${format}`,
          {
            headers: { Accept: "application/octet-stream" },
          }
        );
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `document.${format}`;
        a.click();
        URL.revokeObjectURL(url);
      } catch {
        // 다운로드 실패 시 마크다운 직접 다운로드 (fallback)
        if (format === "md") {
          const blob = new Blob([markdown], { type: "text/markdown" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = "document.md";
          a.click();
          URL.revokeObjectURL(url);
        }
      }
    },
    [docId, markdown]
  );

  // 처음으로 돌아가기
  const handleReset = useCallback(() => {
    setStep(1);
    setSelectedType(null);
    setSituation("");
    setMarkdown("");
    setDocId(null);
    setStatusMessage("");
  }, []);

  const selectedTypeInfo = DOC_TYPES.find((t) => t.id === selectedType);

  return (
    <main className="container mx-auto max-w-4xl p-6">
      <h1 className="text-2xl font-bold mb-2">법률 문서 작성</h1>
      <p className="text-muted-foreground mb-6">
        상황을 입력하면 내용증명, 고소장 등 법률 문서 초안을 자동 생성합니다.
      </p>

      {/* 단계 표시 */}
      <div className="flex items-center gap-2 mb-6 text-sm">
        <span
          className={step >= 1 ? "font-semibold text-primary" : "text-muted-foreground"}
        >
          1. 문서 유형 선택
        </span>
        <span className="text-muted-foreground">{"\u2192"}</span>
        <span
          className={step >= 2 ? "font-semibold text-primary" : "text-muted-foreground"}
        >
          2. 상황 입력
        </span>
        <span className="text-muted-foreground">{"\u2192"}</span>
        <span
          className={step >= 3 ? "font-semibold text-primary" : "text-muted-foreground"}
        >
          3. 문서 확인
        </span>
      </div>

      <Separator className="mb-6" />

      {/* Step 1: 문서 유형 선택 */}
      {step === 1 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {DOC_TYPES.map((docType) => (
            <Card
              key={docType.id}
              className="cursor-pointer hover:ring-2 hover:ring-primary/50 transition-all"
              onClick={() => handleSelectType(docType.id)}
            >
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <span className="text-2xl">{docType.emoji}</span>
                  {docType.label}
                </CardTitle>
                <CardDescription>{docType.desc}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      )}

      {/* Step 2: 상황 입력 */}
      {step === 2 && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 mb-2">
            <Button variant="ghost" size="sm" onClick={handleReset}>
              {"\u2190"} 유형 다시 선택
            </Button>
            {selectedTypeInfo && (
              <span className="text-sm text-muted-foreground">
                선택: {selectedTypeInfo.emoji} {selectedTypeInfo.label}
              </span>
            )}
          </div>

          <Textarea
            placeholder="상황을 구체적으로 설명해주세요. 예: 온라인 쇼핑몰에서 물건을 구매했으나 2주가 지나도 배송이 되지 않고, 판매자가 연락을 받지 않습니다. 결제 금액은 15만원이며..."
            value={situation}
            onChange={(e) => setSituation(e.target.value)}
            className="min-h-40"
          />

          <Button
            size="lg"
            onClick={handleGenerate}
            disabled={!situation.trim()}
          >
            {"\u{1F4C4}"} 문서 생성
          </Button>
        </div>
      )}

      {/* Step 3: 마크다운 프리뷰 + 다운로드 */}
      {step === 3 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" onClick={handleReset}>
                {"\u2190"} 처음으로
              </Button>
              {selectedTypeInfo && (
                <span className="text-sm text-muted-foreground">
                  {selectedTypeInfo.emoji} {selectedTypeInfo.label}
                </span>
              )}
            </div>

            {/* 다운로드 버튼 */}
            {docId && !isGenerating && (
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleDownload("hwp")}
                >
                  HWP
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleDownload("pdf")}
                >
                  PDF
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleDownload("md")}
                >
                  MD
                </Button>
              </div>
            )}
          </div>

          {/* 진행 상태 */}
          {statusMessage && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground animate-pulse">
              <span className="inline-block h-2 w-2 rounded-full bg-primary animate-ping" />
              {statusMessage}
            </div>
          )}

          {/* 마크다운 렌더링 영역 */}
          <Card>
            <CardContent>
              <ScrollArea className="h-[500px]">
                <div className="prose prose-sm dark:prose-invert max-w-none whitespace-pre-wrap">
                  {markdown || (
                    <span className="text-muted-foreground">
                      문서가 생성되면 여기에 표시됩니다...
                    </span>
                  )}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      )}
    </main>
  );
}
