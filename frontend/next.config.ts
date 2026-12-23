import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // STATIC_EXPORT=1 npm run build writes plain files to out/ (for cPanel hosting)
  ...(process.env.STATIC_EXPORT === "1" && { output: "export" as const }),
  images: {
    remotePatterns: [
      {
        protocol: "http",
        hostname: "localhost",
        port: "7860",
        pathname: "/static/**",
      },
      {
        protocol: "http",
        hostname: "127.0.0.1",
        port: "7860",
        pathname: "/static/**",
      },
    ],
  },
};

export default nextConfig;
