import { Router } from "express";

const router = Router();

/**
 * POST /convert
 * Markdown → HWPX 변환 (향후 kordoc에 markdownToHwpx 추가 시 구현)
 * 현재는 placeholder — Markdown을 텍스트 파일로 반환
 */
router.post("/", async (req, res) => {
  try {
    const { markdown } = req.body;
    if (!markdown) {
      res.status(400).json({ error: "markdown 필드가 필요합니다" });
      return;
    }

    // TODO: kordoc에 markdownToHwpx가 추가되면 교체
    // 현재는 Markdown을 그대로 텍스트 파일로 반환
    const buffer = Buffer.from(markdown, "utf-8");

    res.setHeader("Content-Type", "text/markdown; charset=utf-8");
    res.setHeader("Content-Disposition", "attachment; filename=document.md");
    res.send(buffer);
  } catch (error) {
    res.status(500).json({ error: String(error) });
  }
});

export default router;
