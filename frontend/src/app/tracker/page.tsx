"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardAction,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { apiFetch } from "@/lib/api";

// 타입 정의
interface WatchedLaw {
  id: string;
  name: string;
  last_checked: string;
}

interface HistoryEntry {
  id: string;
  changed_at: string;
  old_text: string;
  new_text: string;
  summary: string;
}

interface SuggestResult {
  suggestions: string[];
}

export default function TrackerPage() {
  // 법령 등록 폼 상태
  const [newLawName, setNewLawName] = useState("");
  const [email, setEmail] = useState("");
  const [slackWebhook, setSlackWebhook] = useState("");

  // 자동완성 상태
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const suggestTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // 목록 상태
  const [watchedLaws, setWatchedLaws] = useState<WatchedLaw[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // 변경 이력 상태
  const [selectedLaw, setSelectedLaw] = useState<WatchedLaw | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);

  const [error, setError] = useState("");

  // 등록된 법령 목록 조회
  const fetchWatchedLaws = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await apiFetch<WatchedLaw[]>("/api/tracker/list");
      setWatchedLaws(data);
    } catch (err) {
      setError(
        `목록 조회 실패: ${err instanceof Error ? err.message : String(err)}`
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchWatchedLaws();
  }, [fetchWatchedLaws]);

  // 법령명 자동완성
  const handleLawNameChange = useCallback(
    (value: string) => {
      setNewLawName(value);

      // 디바운스
      if (suggestTimeoutRef.current) {
        clearTimeout(suggestTimeoutRef.current);
      }

      if (value.trim().length < 2) {
        setSuggestions([]);
        setShowSuggestions(false);
        return;
      }

      suggestTimeoutRef.current = setTimeout(async () => {
        try {
          const data = await apiFetch<SuggestResult>(
            `/api/tracker/suggest?q=${encodeURIComponent(value)}`
          );
          setSuggestions(data.suggestions || []);
          setShowSuggestions(true);
        } catch {
          setSuggestions([]);
        }
      }, 300);
    },
    []
  );

  // 자동완성 항목 선택
  const handleSelectSuggestion = useCallback((name: string) => {
    setNewLawName(name);
    setShowSuggestions(false);
    setSuggestions([]);
  }, []);

  // 법령 등록
  const handleRegister = useCallback(async () => {
    if (!newLawName.trim()) return;
    setError("");

    try {
      await apiFetch<WatchedLaw>("/api/tracker/register", {
        method: "POST",
        body: JSON.stringify({
          name: newLawName.trim(),
          email: email.trim() || undefined,
          slack_webhook: slackWebhook.trim() || undefined,
        }),
      });
      setNewLawName("");
      setEmail("");
      setSlackWebhook("");
      await fetchWatchedLaws();
    } catch (err) {
      setError(
        `등록 실패: ${err instanceof Error ? err.message : String(err)}`
      );
    }
  }, [newLawName, email, slackWebhook, fetchWatchedLaws]);

  // 법령 삭제
  const handleDelete = useCallback(
    async (id: string) => {
      try {
        await apiFetch(`/api/tracker/${id}`, { method: "DELETE" });
        // 선택된 법령이 삭제되면 이력 초기화
        if (selectedLaw?.id === id) {
          setSelectedLaw(null);
          setHistory([]);
        }
        await fetchWatchedLaws();
      } catch (err) {
        setError(
          `삭제 실패: ${err instanceof Error ? err.message : String(err)}`
        );
      }
    },
    [selectedLaw, fetchWatchedLaws]
  );

  // 변경 이력 조회
  const handleSelectLaw = useCallback(async (law: WatchedLaw) => {
    setSelectedLaw(law);
    setIsLoadingHistory(true);
    setHistory([]);

    try {
      const data = await apiFetch<HistoryEntry[]>(
        `/api/tracker/${law.id}/history`
      );
      setHistory(data);
    } catch (err) {
      setError(
        `이력 조회 실패: ${err instanceof Error ? err.message : String(err)}`
      );
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  return (
    <main className="container mx-auto max-w-4xl p-6">
      <h1 className="text-2xl font-bold mb-2">법령 변경 추적</h1>
      <p className="text-muted-foreground mb-6">
        관심 법령을 등록하면 개정 시 알림을 받을 수 있습니다.
      </p>

      {/* 에러 메시지 */}
      {error && (
        <div className="mb-4 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
          <button
            className="ml-2 underline"
            onClick={() => setError("")}
          >
            닫기
          </button>
        </div>
      )}

      {/* 법령 등록 폼 */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>{"\u{1F4E2}"} 법령 등록</CardTitle>
          <CardDescription>
            추적할 법령명을 입력하고 알림 설정을 추가하세요.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* 법령명 입력 (자동완성) */}
            <div className="relative md:col-span-2">
              <Input
                placeholder="법령명을 입력하세요 (예: 개인정보 보호법)"
                value={newLawName}
                onChange={(e) =>
                  handleLawNameChange((e.target as HTMLInputElement).value)
                }
                onBlur={() => {
                  // blur 시 약간의 딜레이 후 닫기 (클릭 이벤트 처리를 위해)
                  setTimeout(() => setShowSuggestions(false), 200);
                }}
                onFocus={() => {
                  if (suggestions.length > 0) setShowSuggestions(true);
                }}
              />
              {/* 자동완성 드롭다운 */}
              {showSuggestions && suggestions.length > 0 && (
                <div className="absolute z-10 mt-1 w-full rounded-lg border bg-background shadow-lg">
                  {suggestions.map((name, idx) => (
                    <button
                      key={idx}
                      className="w-full px-3 py-2 text-left text-sm hover:bg-muted transition-colors first:rounded-t-lg last:rounded-b-lg"
                      onMouseDown={() => handleSelectSuggestion(name)}
                    >
                      {name}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <Input
              type="email"
              placeholder="이메일 알림 (선택)"
              value={email}
              onChange={(e) =>
                setEmail((e.target as HTMLInputElement).value)
              }
            />
            <Input
              placeholder="Slack Webhook URL (선택)"
              value={slackWebhook}
              onChange={(e) =>
                setSlackWebhook((e.target as HTMLInputElement).value)
              }
            />
          </div>

          <Button
            className="mt-4"
            onClick={handleRegister}
            disabled={!newLawName.trim()}
          >
            등록
          </Button>
        </CardContent>
      </Card>

      <Separator className="mb-6" />

      {/* 등록된 법령 목록 */}
      <h2 className="text-lg font-semibold mb-4">
        {"\u{1F4CB}"} 추적 중인 법령
      </h2>

      {isLoading ? (
        <p className="text-muted-foreground text-sm animate-pulse">
          목록을 불러오는 중...
        </p>
      ) : watchedLaws.length === 0 ? (
        <p className="text-muted-foreground text-sm">
          등록된 법령이 없습니다. 위에서 법령을 등록해주세요.
        </p>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-6">
          {watchedLaws.map((law) => (
            <Card
              key={law.id}
              className={`cursor-pointer transition-all ${
                selectedLaw?.id === law.id
                  ? "ring-2 ring-primary"
                  : "hover:ring-1 hover:ring-primary/30"
              }`}
              onClick={() => handleSelectLaw(law)}
            >
              <CardHeader>
                <CardTitle className="text-sm">{law.name}</CardTitle>
                <CardAction>
                  <Button
                    variant="ghost"
                    size="icon-xs"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(law.id);
                    }}
                    aria-label="삭제"
                  >
                    {"\u{2716}"}
                  </Button>
                </CardAction>
                <CardDescription className="text-xs">
                  마지막 확인: {law.last_checked || "없음"}
                </CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      )}

      {/* 변경 이력 */}
      {selectedLaw && (
        <>
          <Separator className="mb-6" />
          <h2 className="text-lg font-semibold mb-4">
            {"\u{1F4DC}"} {selectedLaw.name} — 변경 이력
          </h2>

          {isLoadingHistory ? (
            <p className="text-muted-foreground text-sm animate-pulse">
              이력을 불러오는 중...
            </p>
          ) : history.length === 0 ? (
            <p className="text-muted-foreground text-sm">
              변경 이력이 없습니다.
            </p>
          ) : (
            <div className="space-y-4">
              {history.map((entry) => (
                <Card key={entry.id}>
                  <CardHeader>
                    <CardTitle className="text-sm">
                      {entry.changed_at}
                    </CardTitle>
                    <CardDescription>{entry.summary}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ScrollArea className="max-h-60">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                        {/* 이전 내용 */}
                        <div>
                          <div className="font-semibold text-destructive mb-1">
                            {"\u2212"} 이전
                          </div>
                          <div className="rounded-lg bg-destructive/5 p-3 whitespace-pre-wrap">
                            {entry.old_text}
                          </div>
                        </div>
                        {/* 변경 내용 */}
                        <div>
                          <div className="font-semibold text-green-600 mb-1">
                            + 변경
                          </div>
                          <div className="rounded-lg bg-green-500/5 p-3 whitespace-pre-wrap">
                            {entry.new_text}
                          </div>
                        </div>
                      </div>
                    </ScrollArea>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </main>
  );
}
