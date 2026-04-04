import Link from "next/link";
import {
  MessageCircleIcon,
  SearchIcon,
  FileTextIcon,
  BellIcon,
  CodeIcon,
} from "lucide-react";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import Disclaimer from "@/components/common/disclaimer";

const FEATURES = [
  {
    href: "/counsel",
    title: "AI 법률 상담",
    description: "AI가 법령과 판례를 기반으로 법률 질문에 답변합니다.",
    icon: MessageCircleIcon,
  },
  {
    href: "/cases",
    title: "판례 분석",
    description: "키워드·조문 기반으로 관련 판례를 검색하고 분석합니다.",
    icon: SearchIcon,
  },
  {
    href: "/docs",
    title: "법률 문서 작성",
    description: "계약서, 내용증명 등 법률 문서 초안을 자동 생성합니다.",
    icon: FileTextIcon,
  },
  {
    href: "/tracker",
    title: "법령 변경 추적",
    description: "관심 법령의 제·개정 현황을 실시간으로 추적합니다.",
    icon: BellIcon,
  },
  {
    href: "/dev-check",
    title: "개발자 법률 체크",
    description: "IT 서비스 개발 시 필요한 법적 요건을 점검합니다.",
    icon: CodeIcon,
  },
] as const;

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      {/* 히어로 섹션 */}
      <section className="flex flex-col items-center justify-center gap-4 bg-gradient-to-b from-primary/5 to-transparent px-4 py-20 text-center sm:py-28">
        <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
          스마트 법률 플랫폼
        </h1>
        <p className="max-w-xl text-lg text-muted-foreground">
          한국 법령 데이터와 AI를 결합한 통합 법률 지원 서비스입니다. 법률 상담,
          판례 분석, 문서 작성, 법령 추적까지 한 곳에서 해결하세요.
        </p>
      </section>

      {/* 기능 카드 */}
      <section className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6">
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ href, title, description, icon: Icon }) => (
            <Link key={href} href={href} className="group">
              <Card className="h-full transition-shadow group-hover:shadow-md">
                <CardHeader>
                  <div className="mb-2 flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Icon className="size-5" />
                  </div>
                  <CardTitle>{title}</CardTitle>
                  <CardDescription>{description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <span className="text-sm font-medium text-primary">
                    시작하기 &rarr;
                  </span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </section>

      {/* 면책 배너 */}
      <section className="mx-auto w-full max-w-4xl px-4 pb-12 sm:px-6">
        <Disclaimer />
      </section>
    </div>
  );
}
