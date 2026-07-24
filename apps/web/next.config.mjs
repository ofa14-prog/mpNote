import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Emit a minimal standalone server bundle for a small production image.
  output: "standalone",
  // Trace workspace dependencies from the monorepo root so the standalone
  // bundle is complete inside Docker.
  outputFileTracingRoot: join(here, "../../"),
  images: {
    // Video thumbnails come from arbitrary provider CDNs.
    remotePatterns: [{ protocol: "https", hostname: "**" }],
  },
};

export default nextConfig;
