"use client";

import { useState } from "react";
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface LawCardProps {
  title: string;
  content: string;
  type: "law" | "precedent";
  url?: string;
}

const TYPE_LABEL: Record<LawCardProps["type"], string> = {
  law: "법령",
  precedent: "판례",
};

const TRUNCATE_LENGTH = 150;

export default function LawCard({ title, content, type, url }: LawCardProps) {
  const [expanded, setExpanded] = useState(false);
  const needsTruncation = content.length > TRUNCATE_LENGTH;
  const displayContent =
    expanded || !needsTruncation
      ? content
      : content.slice(0, TRUNCATE_LENGTH) + "…";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Badge
            variant={type === "law" ? "default" : "secondary"}
          >
            {TYPE_LABEL[type]}
          </Badge>
          <CardTitle className="line-clamp-1">{title}</CardTitle>
        </div>
      </CardHeader>
      <CardContent>
        <p className="whitespace-pre-wrap text-muted-foreground">
          {displayContent}
        </p>
        <div className="mt-3 flex items-center gap-2">
          {needsTruncation && (
            <Button
              variant="link"
              size="sm"
              className="h-auto p-0 text-xs"
              onClick={() => setExpanded((prev) => !prev)}
            >
              {expanded ? "접기" : "더보기"}
            </Button>
          )}
          {url && (
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-primary underline-offset-4 hover:underline"
            >
              원문 보기
            </a>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
