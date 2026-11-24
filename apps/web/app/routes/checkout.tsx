import { CheckoutView } from "~/components/checkout/checkout-view";
import { checkoutStrings } from "~/components/checkout/checkout.strings";
import { layoutStrings } from "./public-layout.strings";

/**
 * The one-screen checkout (Story 5.5). Prerendered as a shell: the cart lives
 * in localStorage, so the form appears after first paint. It is transactional
 * and intentionally absent from the sitemap, with `robots: noindex`.
 */
export function loader() {
  return { title: checkoutStrings.title };
}

export function meta() {
  return [
    { title: `${checkoutStrings.title} — ${layoutStrings.siteName}` },
    { name: "description", content: checkoutStrings.intro },
    { name: "robots", content: "noindex" },
  ];
}

export default function CheckoutRoute() {
  return (
    <div className="mx-auto w-full max-w-content">
      <CheckoutView />
    </div>
  );
}
