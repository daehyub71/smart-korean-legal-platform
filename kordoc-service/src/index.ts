import express from "express";
import parseRouter from "./routes/parse";
import convertRouter from "./routes/convert";
import compareRouter from "./routes/compare";

const app = express();
const PORT = process.env.PORT || 4000;

app.use(express.json({ limit: "50mb" }));

// 라우트 등록
app.use("/parse", parseRouter);
app.use("/convert", convertRouter);
app.use("/compare", compareRouter);

// 헬스체크
app.get("/health", (_req, res) => {
  res.json({ status: "ok" });
});

app.listen(PORT, () => {
  console.log(`kordoc service running on port ${PORT}`);
});

export default app;
