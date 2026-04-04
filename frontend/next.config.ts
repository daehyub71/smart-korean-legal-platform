import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // standalone 출력 모드: Docker 멀티스테이지 빌드에 최적화
  output: "standalone",
};

export default nextConfig;
