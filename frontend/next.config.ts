import type { NextConfig } from "next";
import { apiOrigin } from "./lib/api-origin";

const scriptSrc = process.env.NODE_ENV === "production"
  ? "script-src 'self' 'unsafe-inline'"
  : "script-src 'self' 'unsafe-inline' 'unsafe-eval'";

const SECURITY_HEADERS = [
  {
    key: "Content-Security-Policy",
    value: `default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; ${scriptSrc}; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`,
  },
  { key: "Permissions-Policy", value: "camera=(self), geolocation=()" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "same-origin" },
];

const config: NextConfig = {
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: SECURITY_HEADERS,
      },
      {
        // The Where step's "Find polling units near me" asks for the phone's position, used on the phone only.
        // Location stays off on every other page. A later rule with the same key replaces the one above.
        source: "/o/new/:path*",
        headers: [{ key: "Permissions-Policy", value: "camera=(self), geolocation=(self)" }],
      },
      {
        source: "/workspace/:path*",
        headers: [{ key: "Cache-Control", value: "private, no-store" }],
      },
    ];
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }];
  },
};

export default config;
