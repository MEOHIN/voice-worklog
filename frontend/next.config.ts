import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // 첫 화면은 오늘 일지
  async redirects() {
    return [{ source: "/", destination: "/today", permanent: false }];
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
