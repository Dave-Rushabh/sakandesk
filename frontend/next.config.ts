import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone", // A small server folder, which keeps the Docker image small.
  poweredByHeader: false,
  async redirects() {
    return [{ source: "/", destination: "/en", permanent: false }];
  },
};

export default config;
