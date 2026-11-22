/**
 * Join conditional class names. Components keep their class strings readable
 * without pulling a utility dependency into the design system.
 */
export function cx(
  ...parts: Array<string | false | null | undefined>
): string {
  return parts.filter(Boolean).join(" ");
}
