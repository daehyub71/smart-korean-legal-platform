import { Router } from "express";
import multer from "multer";

const router = Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 500 * 1024 * 1024 } });

/**
 * POST /parse
 * HWP/HWPX/PDF 파일을 Markdown으로 변환
 */
router.post("/", upload.single("file"), async (req, res) => {
  try {
    if (!req.file) {
      res.status(400).json({ error: "파일이 필요합니다" });
      return;
    }

    const { parse } = await import("kordoc");
    // Buffer → ArrayBuffer 변환
    const arrayBuffer = new Uint8Array(req.file.buffer).buffer as ArrayBuffer;
    const result = await parse(arrayBuffer);

    if (!result.success) {
      res.status(422).json({ error: result.error, fileType: result.fileType });
      return;
    }

    res.json({
      markdown: result.markdown,
      fileType: result.fileType,
      isImageBased: result.isImageBased,
      pageCount: result.pageCount,
    });
  } catch (error) {
    res.status(500).json({ error: String(error) });
  }
});

export default router;
