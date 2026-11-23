import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { AdminStatsPayload } from "./lib/admin-types";
import { StatsView } from "./routes/stats";
import { eventLabel } from "./strings";

/**
 * Story 4.2 — the admin stats surface is a calm Arabic-RTL record, not a
 * dashboard. It reads the shop's own event log and shows an honest empty
 * state before later epics begin recording product events.
 */

const payload: AdminStatsPayload = {
  generatedAt: "2026-11-23T10:00:00+00:00",
  analytics: {
    total: 3,
    events: [
      { event: "contact_tap", count: 3, lastAt: "2026-11-23T09:55:00+00:00" },
    ],
  },
  catalog: {
    total: 1,
    events: [
      {
        event: "edition_published",
        count: 1,
        lastAt: "2026-11-23T09:50:00+00:00",
      },
    ],
  },
};

describe("admin stats surface", () => {
  it("renders the shop's own counts with Arabic event labels", () => {
    const html = renderToStaticMarkup(<StatsView payload={payload} />);

    expect(html).toContain("الإحصاءات");
    expect(html).toContain("نقرة تواصل");
    expect(html).toContain("نشر طبعة");
    expect(html).toContain("3");
    expect(html).toContain("1");
    expect(html).toContain("لا متتبّعات خارجية");
  });

  it("shows an honest empty state before the first event", () => {
    const html = renderToStaticMarkup(
      <StatsView
        payload={{
          generatedAt: "2026-11-23T10:00:00+00:00",
          analytics: { total: 0, events: [] },
          catalog: { total: 0, events: [] },
        }}
      />,
    );

    expect(html).toContain("لا توجد أحداث استخدام بعد");
    expect(html).toContain("لا تغييرات مسجّلة بعد");
  });

  it("never shows a raw snake_case event name to staff", () => {
    expect(eventLabel("contact_tap")).toBe("نقرة تواصل");
    expect(eventLabel("edition_published")).toBe("نشر طبعة");
    expect(eventLabel("some_future_event")).toBe("نشاط آخر");
  });
});
