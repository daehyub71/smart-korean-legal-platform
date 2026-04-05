"use client";

import { useCallback, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { PrecedentResult } from "@/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Separator } from "@/components/ui/separator";

// === 판례 상세 타입 ===
interface CaseDetail extends PrecedentResult {
  full_text?: string;
  related_laws?: string[];
}

export default function CasesPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<PrecedentResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedCase, setSelectedCase] = useState<CaseDetail | null>(null);
  const [isDetailLoading, setIsDetailLoading] = useState(false);
  const [error, setError] = useState("");

  // 검색 실행
  const handleSearch = useCallback(async () => {
    const q = query.trim();
    if (!q || isLoading) return;

    setIsLoading(true);
    setError("");
    setResults([]);

    try {
      const data = await apiFetch<PrecedentResult[] | { results: PrecedentResult[] }>(
        `/api/cases/search?q=${encodeURIComponent(q)}`
      );
      setResults(Array.isArray(data) ? data : data.results ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "검색 중 오류가 발생했습니다."
      );
    } finally {
      setIsLoading(false);
    }
  }, [query, isLoading]);

  // 판례 상세 조회
  const handleCardClick = useCallback(async (caseId: string) => {
    setIsDetailLoading(true);
    setSelectedCase(null);

    try {
      const detail = await apiFetch<CaseDetail>(`/api/cases/${caseId}`);
      setSelectedCase(detail);
    } catch (err) {
      setSelectedCase(null);
      setError(
        err instanceof Error
          ? err.message
          : "상세 정보를 불러오는 중 오류가 발생했습니다."
      );
      setIsDetailLoading(false);
    } finally {
      setIsDetailLoading(false);
    }
  }, []);

  // Enter 키로 검색
  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleSearch();
    }
  };

  return (
    <main className="container mx-auto max-w-6xl p-4 md:p-6">
      <h1 className="mb-2 text-2xl font-bold">판례 분석</h1>
      <p className="mb-6 text-sm text-muted-foreground">
        판례를 검색하고, 요약하고, 유사 판례를 추천받으세요.
      </p>

      {/* 검색 바 */}
      <div className="mb-6 flex gap-2">
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="판례명, 키워드, 법원명 등을 검색하세요..."
          disabled={isLoading}
          className="h-10"
        />
        <Button
          onClick={handleSearch}
          disabled={isLoading || !query.trim()}
          size="lg"
          className="shrink-0"
        >
          {isLoading ? (
            <span className="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
          ) : (
            "검색"
          )}
        </Button>
      </div>

      {/* 에러 메시지 */}
      {error && (
        <div className="mb-4 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* 검색 결과 */}
      {results.length > 0 && (
        <div className="mb-2 text-sm text-muted-foreground">
          검색 결과: {results.length}건
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {results.map((item) => (
          <Card
            key={item.case_id}
            className="cursor-pointer transition-shadow hover:ring-2 hover:ring-primary/30"
            onClick={() => handleCardClick(item.case_id)}
          >
            <CardHeader>
              <CardTitle className="line-clamp-2 text-sm">
                {item.case_name}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
                <Badge variant="outline">{item.court}</Badge>
                <span>{item.date}</span>
                <Badge variant="secondary">{item.case_type}</Badge>
              </div>
              {item.summary && (
                <p className="line-clamp-3 text-xs text-muted-foreground">
                  {item.summary}
                </p>
              )}
              {item.keywords && item.keywords.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {item.keywords.slice(0, 3).map((kw) => (
                    <Badge key={kw} variant="secondary">
                      {kw}
                    </Badge>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* 검색 결과 없음 */}
      {!isLoading && results.length === 0 && query.trim() && !error && (
        <div className="py-20 text-center text-muted-foreground">
          <p className="text-lg font-medium">검색 결과가 없습니다</p>
          <p className="mt-1 text-sm">다른 키워드로 다시 검색해 보세요.</p>
        </div>
      )}

      {/* 초기 상태 */}
      {!isLoading && results.length === 0 && !query.trim() && !error && (
        <div className="py-20 text-center text-muted-foreground">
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
            className="mx-auto mb-4 opacity-50"
          >
            <circle cx="11" cy="11" r="8" />
            <path d="m21 21-4.3-4.3" />
          </svg>
          <p className="text-lg font-medium">판례 검색</p>
          <p className="mt-1 text-sm">
            키워드를 입력하여 판례를 검색하세요.
          </p>
        </div>
      )}

      {/* 상세 다이얼로그 */}
      <Dialog
        open={selectedCase !== null || isDetailLoading}
        onOpenChange={(open) => {
          if (!open) {
            setSelectedCase(null);
            setIsDetailLoading(false);
          }
        }}
      >
        <DialogContent className="sm:max-w-2xl">
          {isDetailLoading && !selectedCase ? (
            <div className="flex items-center justify-center py-12">
              <span className="inline-block size-6 animate-spin rounded-full border-2 border-current border-t-transparent" />
              <span className="ml-2 text-sm text-muted-foreground">
                불러오는 중...
              </span>
            </div>
          ) : selectedCase ? (
            <>
              <DialogHeader>
                <DialogTitle>{selectedCase.case_name}</DialogTitle>
                <DialogDescription>
                  <span className="flex flex-wrap items-center gap-2">
                    <Badge variant="outline">{selectedCase.court}</Badge>
                    <span>{selectedCase.date}</span>
                    <Badge variant="secondary">{selectedCase.case_type}</Badge>
                  </span>
                </DialogDescription>
              </DialogHeader>

              <Separator />

              <ScrollArea className="max-h-[60vh]">
                <div className="flex flex-col gap-4">
                  {/* 요약 */}
                  {selectedCase.summary && (
                    <div>
                      <h3 className="mb-1.5 text-sm font-semibold">요약</h3>
                      <p className="text-sm leading-relaxed text-muted-foreground">
                        {selectedCase.summary}
                      </p>
                    </div>
                  )}

                  {/* 키워드 */}
                  {selectedCase.keywords && selectedCase.keywords.length > 0 && (
                    <div>
                      <h3 className="mb-1.5 text-sm font-semibold">키워드</h3>
                      <div className="flex flex-wrap gap-1.5">
                        {selectedCase.keywords.map((kw) => (
                          <Badge key={kw} variant="secondary">
                            {kw}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 관련 법령 */}
                  {selectedCase.related_laws &&
                    selectedCase.related_laws.length > 0 && (
                      <div>
                        <h3 className="mb-1.5 text-sm font-semibold">
                          관련 법령
                        </h3>
                        <ul className="list-inside list-disc text-sm text-muted-foreground">
                          {selectedCase.related_laws.map((law) => (
                            <li key={law}>{law}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                  {/* 전문 */}
                  {selectedCase.full_text && (
                    <div>
                      <h3 className="mb-1.5 text-sm font-semibold">
                        판결 전문
                      </h3>
                      <p className="whitespace-pre-wrap text-sm leading-relaxed text-muted-foreground">
                        {selectedCase.full_text}
                      </p>
                    </div>
                  )}
                </div>
              </ScrollArea>
            </>
          ) : null}
        </DialogContent>
      </Dialog>
    </main>
  );
}
