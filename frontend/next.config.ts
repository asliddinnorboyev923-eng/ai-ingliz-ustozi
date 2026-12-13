import type { NextConfig } from "next";

// Brauzer faqat frontend domeniga murojaat qiladi; /api va /media backendga uzatiladi.
const backend = process.env.BACKEND_URL || "http://localhost:8000";

const config: NextConfig = {
  output: "standalone",
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
      { source: "/media/:path*", destination: `${backend}/media/:path*` },
    ];
  },
};

export default config;
