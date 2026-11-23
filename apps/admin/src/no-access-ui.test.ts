import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/**
 * Story 2.6's UI-absence guard: the product has no roles or permissions
 * surface. The one `can_manage_users` flag is a boolean on the account, never
 * a tree, matrix, or admin screen. This scans the SPA source so a future
 * component cannot quietly introduce one.
 */

const SOURCE_ROOT = fileURLToPath(new URL(".", import.meta.url));

function sourceFiles(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) return sourceFiles(full);
    if (!entry.name.endsWith(".ts") && !entry.name.endsWith(".tsx")) return [];
    if (entry.name.endsWith(".test.ts") || entry.name.endsWith(".test.tsx")) {
      return [];
    }
    return [full];
  });
}

const FORBIDDEN: RegExp[] = [
  /\brbac\b/i,
  /\bpermissions?\b/i,
  /\broles\b/i,
  /role_permission/i,
  /["'`]\/roles/,
  /["'`]\/permissions/,
];

describe("no roles/permissions surface exists", () => {
  it("contains no RBAC vocabulary, route, or component in the admin source", () => {
    const offenders: string[] = [];
    for (const file of sourceFiles(SOURCE_ROOT)) {
      const text = readFileSync(file, "utf8");
      for (const pattern of FORBIDDEN) {
        if (pattern.test(text)) {
          offenders.push(`${path.relative(SOURCE_ROOT, file)}: ${pattern}`);
        }
      }
    }
    expect(offenders).toEqual([]);
  });
});
