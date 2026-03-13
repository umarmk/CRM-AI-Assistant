import { describe, expect, it } from "vitest";

import { buildContentSecurityPolicy, buildSecurityHeaders } from "./security-headers";

describe("security headers", () => {
  it("omits the CSP header in development while keeping the other security headers", () => {
    const headers = buildSecurityHeaders("development");

    expect(headers.find((header) => header.key === "Content-Security-Policy")).toBeUndefined();
    expect(headers.map((header) => header.key)).toEqual([
      "Referrer-Policy",
      "X-Content-Type-Options",
      "X-Frame-Options",
      "Permissions-Policy",
    ]);
  });

  it("includes the strict CSP header outside development", () => {
    const headers = buildSecurityHeaders("production");
    const cspHeader = headers.find((header) => header.key === "Content-Security-Policy");

    expect(cspHeader?.value).toBe(buildContentSecurityPolicy("production"));
    expect(cspHeader?.value).toContain("default-src 'self'");
    expect(cspHeader?.value).toContain("script-src 'self'");
    expect(cspHeader?.value).not.toContain("unsafe-eval");
  });
});
