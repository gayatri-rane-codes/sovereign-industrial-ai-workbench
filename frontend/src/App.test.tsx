import { beforeAll, describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";

beforeAll(() => {
  if (!globalThis.ResizeObserver) {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
  }
});

describe("Frontend Foundation Shell", () => {
  it("renders persistent ON-PREMISE and READ-ONLY badges and desktop layout", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/fleet"]}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText("ON-PREMISE")).toBeTruthy();
    expect(screen.getByText("READ-ONLY")).toBeTruthy();
    expect(screen.getByText("Fleet Telemetry & Health Foundation")).toBeTruthy();
  });
});
