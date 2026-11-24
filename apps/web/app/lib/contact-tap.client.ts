/**
 * The Gulf welcome mat's contact-tap beacon (Story 5.8, SC-12).
 *
 * Fire-and-forget on purpose: a tap must open WhatsApp/email immediately, so
 * the event is sent with `keepalive` and no failure path can block or announce
 * anything. The server derives the page path from its allow-list, so only the
 * channel and the known page key travel.
 */
export type ContactChannel = "whatsapp" | "email";

export function reportContactTap(
  channel: ContactChannel,
  page = "gulf",
): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    void fetch("/api/analytics/contact-tap", {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ channel, page }),
      keepalive: true,
    }).catch(() => undefined);
  } catch {
    // A blocked beacon never stands between the buyer and the conversation.
  }
}
