import { AttributionLine, RecordBlock, Seal } from "@dalfk/ui";

import type { Route } from "./+types/home";
import { homeStrings } from "./home.strings";

export function meta(_args: Route.MetaArgs) {
  return [
    { title: homeStrings.title },
    { name: "description", content: homeStrings.description },
  ];
}

export default function Home() {
  return (
    <main id="main" className="mx-auto w-full max-w-content px-4 py-10">
      <header className="flex items-start gap-4">
        <Seal size={56} label={homeStrings.sealLabel} />
        <div>
          <h1 className="text-h1 font-bold text-brand-900">
            {homeStrings.heading}
          </h1>
          <p className="mt-1 text-body-lg text-ink-muted">{homeStrings.intro}</p>
        </div>
      </header>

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
    </main>
  );
}
