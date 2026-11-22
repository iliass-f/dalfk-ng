import { AttributionLine, RecordBlock, Seal } from "@dalfk/ui";

import { WhatsNewShelf } from "~/components/whats-new-shelf";
import { fetchWhatsNew, publicOrigin } from "~/lib/internal-api.server";
import type { WhatsNewPayload } from "~/lib/listing-types";
import type { Route } from "./+types/home";
import { homeStrings } from "./home.strings";

export async function loader() {
  // Offline image builds (DALFK_SKIP_PRERENDER=1) have no API to talk to.
  // The baked page is a bootstrap placeholder that hydrates and refetches;
  // an empty shelf is the honest state, not an error page.
  if (process.env.DALFK_SKIP_PRERENDER === "1") {
    return {
      origin: publicOrigin(),
      whatsNew: {
        generatedAt: new Date(0).toISOString(),
        windowDays: 30,
        entries: [],
      } satisfies WhatsNewPayload,
    };
  }
  return {
    origin: publicOrigin(),
    whatsNew: await fetchWhatsNew(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  const origin = data?.origin ?? "";
  return [
    { title: homeStrings.title },
    { name: "description", content: homeStrings.description },
    { tagName: "link", rel: "canonical", href: `${origin}/` },
  ];
}

const ctaClass =
  "inline-flex min-h-11 items-center border px-4 font-sans-ar text-label font-semibold";

export default function Home({ loaderData }: Route.ComponentProps) {
  const { whatsNew } = loaderData;

  return (
    <div className="mx-auto w-full max-w-content">
      <header className="flex items-start gap-4">
        <Seal size={56} label={homeStrings.sealLabel} />
        <div>
          <h1 className="text-h1 font-bold text-brand-900">
            {homeStrings.heading}
          </h1>
          <p className="mt-1 text-body-lg text-ink-muted">{homeStrings.intro}</p>
        </div>
      </header>

      <div className="mt-6 flex flex-wrap gap-3">
        <a
          href="/catalog"
          className={`${ctaClass} border-brand-700 bg-brand-700 text-paper hover:bg-brand-900`}
        >
          {homeStrings.catalogCta}
        </a>
        <a
          href="/categories"
          className={`${ctaClass} border-frame text-ink hover:border-brand-500 hover:text-brand-700`}
        >
          {homeStrings.categoriesCta}
        </a>
        <a
          href="/authors"
          className={`${ctaClass} border-frame text-ink hover:border-brand-500 hover:text-brand-700`}
        >
          {homeStrings.authorsCta}
        </a>
      </div>

      <WhatsNewShelf payload={whatsNew} />

      <RecordBlock
        as="article"
        variant="tinted"
        title={homeStrings.promiseTitle}
        titleId="home-promise"
        className="mt-8"
      >
        <p className="text-body text-ink">{homeStrings.promise}</p>
        <AttributionLine kind="published-by" className="mt-3" />
      </RecordBlock>
    </div>
  );
}
