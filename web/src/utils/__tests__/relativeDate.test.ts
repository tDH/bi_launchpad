import { describe, it, expect } from "vitest";
import { formatRelative } from "../relativeDate";

const NOW = new Date("2026-04-29T12:00:00Z");

function ago(ms: number): string {
  return new Date(NOW.getTime() - ms).toISOString();
}

describe("formatRelative", () => {
  it("returns 'just now' for sub-minute differences", () => {
    expect(formatRelative(ago(30_000), NOW)).toBe("just now");
  });

  it("returns minutes for differences under an hour", () => {
    expect(formatRelative(ago(5 * 60_000), NOW)).toBe("5m ago");
    expect(formatRelative(ago(59 * 60_000), NOW)).toBe("59m ago");
  });

  it("returns hours for differences under a day", () => {
    expect(formatRelative(ago(2 * 3_600_000), NOW)).toBe("2h ago");
    expect(formatRelative(ago(23 * 3_600_000), NOW)).toBe("23h ago");
  });

  it("returns days for differences under 30 days", () => {
    expect(formatRelative(ago(3 * 86_400_000), NOW)).toBe("3d ago");
    expect(formatRelative(ago(14 * 86_400_000), NOW)).toBe("14d ago");
  });

  it("returns months for differences under a year", () => {
    expect(formatRelative(ago(60 * 86_400_000), NOW)).toBe("2mo ago");
    expect(formatRelative(ago(300 * 86_400_000), NOW)).toBe("10mo ago");
  });

  it("returns years for differences over a year", () => {
    expect(formatRelative(ago(400 * 86_400_000), NOW)).toBe("1y ago");
    expect(formatRelative(ago(800 * 86_400_000), NOW)).toBe("2y ago");
  });

  it("returns empty string for an unparseable date", () => {
    expect(formatRelative("not-a-date", NOW)).toBe("");
  });
});
