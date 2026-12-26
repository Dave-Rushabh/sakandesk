import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone", // A small server folder, which keeps the Docker image small.
  poweredByHeader: false,
  experimental: { serverActions: { bodySizeLimit: "4.5mb" } }, // For the import file (4 MB).
  async redirects() {
    return [{ source: "/", destination: "/en", permanent: false }];
  },
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" }, // No other site may show ours in a frame.
        { key: "Referrer-Policy", value: "same-origin" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        { key: "Strict-Transport-Security", value: "max-age=31536000" },
      ],
    }];
  },
};

export default config;
