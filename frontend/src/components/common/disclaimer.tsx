"use client";

import { useState } from "react";
import { AlertTriangleIcon, XIcon } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function Disclaimer() {
  const [dismissed, setDismissed] = useState(false);

  if (dismissed) return null;

  return (
    <div className="relative rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-200">
      <div className="flex items-start gap-3 pr-8">
        <AlertTriangleIcon className="mt-0.5 size-4 shrink-0" />
        <p>
          본 서비스는 법률 자문이 아닌 참고용 정보를 제공합니다. 중요한 법적
          결정은 반드시 전문 변호사와 상담하세요.
        </p>
      </div>
      <Button
        variant="ghost"
        size="icon-xs"
        className="absolute right-2 top-2 text-amber-700 hover:text-amber-900 dark:text-amber-400 dark:hover:text-amber-200"
        onClick={() => setDismissed(true)}
        aria-label="닫기"
      >
        <XIcon className="size-3.5" />
      </Button>
    </div>
  );
}
