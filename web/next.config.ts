import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export",
  images: { unoptimized: true },
  trailingSlash: true,
  // GitHub Pages project site: https://aryansingla.github.io/job-assistant/
  basePath: "/job-assistant",
  assetPrefix: "/job-assistant/",
};

export default nextConfig;
