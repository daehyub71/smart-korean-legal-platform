import { Router } from "express";
import multer from "multer";

const router = Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 500 * 1024 * 1024 } });

/**
 * POST /compare
 * 두 문서를 파싱하여 Markdown 기준으로 비교
 */
router.post("/", upload.fields([{ name: "fileA", maxCount: 1 }, { name: "fileB", maxCount: 1 }]), async (req, res) => {
  try {
    const files = req.files as { [fieldname: string]: Express.Multer.File[] };
    const fileA = files?.fileA?.[0];
    const fileB = files?.fileB?.[0];

    if (!fileA || !fileB) {
      res.status(400).json({ error: "fileA와 fileB 두 파일이 필요합니다" });
      return;
    }

    const { parse } = await import("kordoc");

    // Buffer → ArrayBuffer 변환
    const toArrayBuffer = (buf: Buffer): ArrayBuffer =>
      new Uint8Array(buf).buffer as ArrayBuffer;

    const [resultA, resultB] = await Promise.all([
      parse(toArrayBuffer(fileA.buffer)),
      parse(toArrayBuffer(fileB.buffer)),
    ]);

    if (!resultA.success || !resultB.success) {
      res.status(422).json({
        error: "파일 파싱 실패",
        errorA: resultA.error,
        errorB: resultB.error,
      });
      return;
    }

    // 간단한 라인 기반 diff
    const linesA = (resultA.markdown || "").split("\n");
    const linesB = (resultB.markdown || "").split("\n");

    res.json({
      fileA: { fileType: resultA.fileType, lineCount: linesA.length },
      fileB: { fileType: resultB.fileType, lineCount: linesB.length },
      markdownA: resultA.markdown,
      markdownB: resultB.markdown,
    });
  } catch (error) {
    res.status(500).json({ error: String(error) });
  }
});

export default router;
