export interface SecurityHeader {
  key: string;
  value: string;
}

const DEV_CONNECT = "ws://localhost:3000 ws://127.0.0.1:3000";
const API_CONNECT = "http://127.0.0.1:8000 http://localhost:8000";

export function buildContentSecurityPolicy(nodeEnv: string): string {
  return [
    "default-src 'self'",
    `connect-src 'self' ${API_CONNECT} ${nodeEnv === "development" ? DEV_CONNECT : ""}`.trim(),
    "img-src 'self' data: blob:",
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    "script-src 'self'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

export function buildSecurityHeaders(
  nodeEnv: string = process.env.NODE_ENV ?? "development",
): SecurityHeader[] {
  const headers: SecurityHeader[] = [
    { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "X-Frame-Options", value: "DENY" },
    { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  ];

  if (nodeEnv !== "development") {
    headers.unshift({
      key: "Content-Security-Policy",
      value: buildContentSecurityPolicy(nodeEnv),
    });
  }

  return headers;
}
