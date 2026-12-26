import type { NextConfig } from "next";

// In GitHub Codespaces the site has its own web address. Next.js refuses forms from an address
// it doesn't know, so add this one. Everywhere else the list is empty and the rule stays strict.
const codespace = process.env.CODESPACE_NAME;
const codespaceHosts = codespace ? [`${codespace}-3000.app.github.dev`, "localhost:3000"] : [];

const config: NextConfig = {
  allowedDevOrigins: codespaceHosts,
  output: "standalone", // A small server folder, which keeps the Docker image small.
  poweredByHeader: false,
  experimental: { serverActions: { bodySizeLimit: "4.5mb", allowedOrigins: codespaceHosts } }, // For the import file (4 MB).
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
