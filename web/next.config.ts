import type { NextConfig } from "next";

// The site is a client-side app that talks to the Agent Market API, so the
// cache-components / partial-prefetching options from the template are off.
const nextConfig: NextConfig = {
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
