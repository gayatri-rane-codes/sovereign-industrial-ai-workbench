import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, authHeaders, fleetApi } from "./client";

describe("fleetApi client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("builds bearer auth headers when token is provided", () => {
    expect(authHeaders("tok-123")).toEqual({ Authorization: "Bearer tok-123" });
    expect(authHeaders()).toEqual({});
  });

  it("fetches machine health with encoded id", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      text: async () => JSON.stringify({ machine_id: "CNC-001", health_score: 88 }),
    } as Response);

    const res = await fleetApi.getMachineHealth("CNC-001", "secret");
    expect(res.health_score).toBe(88);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/machines/CNC-001/health",
      expect.objectContaining({
        headers: expect.objectContaining({ Authorization: "Bearer secret" }),
      })
    );
  });

  it("throws ApiError on non-ok response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 403,
      text: async () => JSON.stringify({ detail: "Forbidden" }),
    } as Response);

    await expect(fleetApi.getMachineHealth("CNC-001")).rejects.toBeInstanceOf(ApiError);
  });
});
