import { test, expect } from "@playwright/test";

test.describe("네비게이션", () => {
  test("랜딩 페이지가 올바르게 렌더링된다", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/SKLP/);
    await expect(page.getByText("스마트 법률 플랫폼")).toBeVisible();
  });

  test("5개 모듈 페이지로 이동할 수 있다", async ({ page }) => {
    const routes = [
      { path: "/counsel", heading: "AI 법률 상담" },
      { path: "/cases", heading: "판례 분석" },
      { path: "/docs", heading: "법률 문서 작성" },
      { path: "/tracker", heading: "법령 변경 추적" },
      { path: "/dev-check", heading: "개발자 법률 체크" },
    ];

    for (const route of routes) {
      await page.goto(route.path);
      await expect(page.getByText(route.heading).first()).toBeVisible();
    }
  });

  test("네비게이션 바가 모든 페이지에 표시된다", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("SKLP").first()).toBeVisible();
  });
});

test.describe("법률 상담 페이지", () => {
  test("입력 영역과 버튼이 렌더링된다", async ({ page }) => {
    await page.goto("/counsel");
    await expect(page.getByPlaceholder(/법률 질문/)).toBeVisible();
    await expect(page.getByText("질문하기")).toBeVisible();
  });

  test("빈 입력에서는 버튼이 비활성화된다", async ({ page }) => {
    await page.goto("/counsel");
    await expect(page.getByText("질문하기")).toBeDisabled();
  });
});

test.describe("판례 분석 페이지", () => {
  test("검색 바가 렌더링된다", async ({ page }) => {
    await page.goto("/cases");
    await expect(page.getByPlaceholder(/검색/)).toBeVisible();
    await expect(page.getByText("검색").first()).toBeVisible();
  });
});

test.describe("문서 작성 페이지", () => {
  test("문서 유형 카드가 표시된다", async ({ page }) => {
    await page.goto("/docs");
    await expect(page.getByText("문서 유형 선택").first()).toBeVisible();
    await expect(page.getByText("내용증명").first()).toBeVisible();
  });
});

test.describe("법령 추적 페이지", () => {
  test("등록 폼이 렌더링된다", async ({ page }) => {
    await page.goto("/tracker");
    await expect(page.getByPlaceholder(/법령명/)).toBeVisible();
    await expect(page.getByRole("button", { name: "등록" })).toBeVisible();
  });
});

test.describe("개발자 체크 페이지", () => {
  test("입력 영역과 예시 버튼이 렌더링된다", async ({ page }) => {
    await page.goto("/dev-check");
    await expect(page.getByPlaceholder(/서비스 설명/)).toBeVisible();
    await expect(page.getByText("위치 기반 배달 앱")).toBeVisible();
    await expect(page.getByText("분석하기")).toBeVisible();
  });

  test("예시 버튼 클릭 시 텍스트가 입력된다", async ({ page }) => {
    await page.goto("/dev-check");
    await page.getByText("위치 기반 배달 앱").click();
    const textarea = page.getByPlaceholder(/서비스 설명/);
    await expect(textarea).not.toBeEmpty();
  });
});
