import { AttributionLine, RecordBlock, Seal } from "@dalfk/ui";

import { publicOrigin } from "~/lib/internal-api.server";
import type { Route } from "./+types/home";
import { homeStrings } from "./home.strings";

export function loader() {
  return { origin: publicOrigin() };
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

export default function Home() {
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
