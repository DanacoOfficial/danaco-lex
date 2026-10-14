import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  experimental: { optimizePackageImports: ["lucide-react"] },
  compiler: { removeConsole: process.env.NODE_ENV === "production" },
  async redirects() {
    return [
      {
        source: "/:path*",
        has: [{ type: "host", value: "www.danaco-lex.pl" }],
        destination: "https://danaco-lex.pl/:path*",
        statusCode: 301,
      },
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "SAMEORIGIN" },
          {
            key: "Permissions-Policy",
            value: "geolocation=(), microphone=(), camera=(), payment=()",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
