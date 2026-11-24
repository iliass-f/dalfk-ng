import { reportContactTap } from "~/lib/contact-tap.client";
import { gulfStrings } from "./gulf-page.strings";

const primaryActionClass =
  "flex min-h-14 items-center justify-center bg-brand-500 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-700 active:bg-brand-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus";
const secondaryActionClass =
  "flex min-h-14 items-center justify-center border border-brand-500 px-5 font-sans-ar text-body font-semibold text-brand-700 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus";

export interface GulfPageViewProps {
  contactEmail: string;
}

/**
 * The Gulf welcome mat (Story 5.8, FR-25).
 *
 * A static, image-free page for weak-3G visitors: what the shop sells, how an
 * order from the GCC starts (WhatsApp or email), that shipping is quoted per
 * order, and that payment is a bank transfer after confirmation. Both contact
 * actions are real links; a tap additionally sends the counted
 * `contact_tap` event without delaying the conversation.
 */
export function GulfPageView({ contactEmail }: GulfPageViewProps) {
  const whatsappHref = `${gulfStrings.whatsappHref}?text=${encodeURIComponent(
    gulfStrings.whatsappMessage,
  )}`;
  const emailHref = `mailto:${contactEmail}?subject=${encodeURIComponent(
    gulfStrings.emailSubject,
  )}`;

  return (
    <article className="mx-auto w-full max-w-content">
      <h1 className="font-naskh text-h1 font-bold text-brand-900">
        {gulfStrings.title}
      </h1>
      <p className="mt-3 max-w-prose font-sans-ar text-body-lg text-ink">
        {gulfStrings.intro}
      </p>

      <section
        aria-labelledby="gulf-steps-title"
        className="mt-8 border border-frame bg-paper-tint p-4"
      >
        <h2
          id="gulf-steps-title"
          className="font-naskh text-h2 font-bold text-ink"
        >
          {gulfStrings.stepsTitle}
        </h2>
        <ol className="mt-3 flex flex-col gap-2 font-sans-ar text-body text-ink">
          {gulfStrings.steps.map((step, index) => (
            <li key={step} className="flex gap-3">
              <span
                aria-hidden="true"
                className="flex size-7 shrink-0 items-center justify-center border border-brand-500 bg-paper font-sans-latin text-label font-semibold text-brand-900"
              >
                {index + 1}
              </span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="gulf-contact-title" className="mt-8">
        <h2
          id="gulf-contact-title"
          className="font-naskh text-h2 font-bold text-ink"
        >
          {gulfStrings.contactTitle}
        </h2>
        <div className="mt-3 flex flex-wrap gap-3">
          <a
            href={whatsappHref}
            aria-label={gulfStrings.whatsappAria}
            data-contact-channel="whatsapp"
            onClick={() => reportContactTap("whatsapp")}
            className={primaryActionClass}
          >
            {gulfStrings.whatsapp}
          </a>
          <a
            href={emailHref}
            aria-label={gulfStrings.emailAria(contactEmail)}
            data-contact-channel="email"
            onClick={() => reportContactTap("email")}
            className={secondaryActionClass}
          >
            {gulfStrings.email}
          </a>
        </div>
        <p className="mt-3 font-sans-ar text-meta text-ink-muted">
          {gulfStrings.emailAddressLabel}{" "}
          <span dir="ltr" className="font-sans-latin text-ink">
            {contactEmail}
          </span>
        </p>
      </section>

      <section aria-labelledby="gulf-before-title" className="mt-8">
        <h2
          id="gulf-before-title"
          className="font-naskh text-h2 font-bold text-ink"
        >
          {gulfStrings.beforeTitle}
        </h2>
        <ul className="mt-2 flex list-inside list-disc flex-col gap-1 font-sans-ar text-body text-ink">
          {gulfStrings.before.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <p className="mt-8 max-w-prose font-sans-ar text-meta text-ink-muted">
        {gulfStrings.framing}
      </p>

      <p className="mt-6">
        <a
          href="/catalog"
          className="font-sans-ar text-label font-semibold text-brand-700 underline underline-offset-2 hover:text-brand-900"
        >
          {gulfStrings.browse}
        </a>
      </p>
    </article>
  );
}
