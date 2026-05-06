import { afterEach, describe, expect, it, vi } from "vitest";

import { exportRunToHubSpot, previewHubSpotExport } from "./api";

describe("HubSpot export API", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loads export preview from run-specific endpoint", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({ workflow_run_id: "run_123", deal: { properties: {} }, note: { body: "" }, tasks: [] }),
    } as Response);

    await previewHubSpotExport("run_123");

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/workflows/runs/run_123/hubspot-export/preview",
      expect.objectContaining({ cache: "no-store" }),
    );
  });

  it("posts export confirmation to run-specific endpoint", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({ workflow_run_id: "run_123", status: "succeeded", tasks: [] }),
    } as Response);

    await exportRunToHubSpot("run_123");

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/workflows/runs/run_123/hubspot-export",
      expect.objectContaining({ method: "POST" }),
    );
  });
});
