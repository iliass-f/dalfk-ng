import type { LedgerOrder } from "../lib/admin-types";
import { formatWhen } from "../lib/datetime";
import { money } from "../lib/money";
import { orderStateLabel, slipStrings } from "../strings";

/**
 * The printable packing slip (Story 5.7, FR-24).
 *
 * A plain document, not a card: the shop's identity, the order's number and
 * date, the customer's city/note, every line with its quantity and totals, and
 * the computed total labelled as preparer guidance. Screen-only controls and
 * the admin chrome carry `print:hidden`; borders switch to ink so the sheet
 * stays legible in monochrome.
 */
export function PackingSlip({ order }: { order: LedgerOrder }) {
  return (
    <article
      aria-labelledby="slip-title"
      className="mx-auto w-full max-w-3xl bg-paper p-6 text-ink print:max-w-none print:p-0 print:text-ink"
    >
      <header className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-ink pb-3 print:border-ink">
        <div>
          <p className="font-sans-ar text-label font-semibold text-brand-900">
            {slipStrings.shop}
          </p>
          <h1
            id="slip-title"
            className="font-naskh text-h1 font-bold text-ink"
          >
            {slipStrings.title}
          </h1>
        </div>
        <div className="font-sans-ar text-meta text-ink-muted">
          <p>{slipStrings.orderNumber(order.id)}</p>
          <p>{slipStrings.createdAt(formatWhen(order.createdAt))}</p>
          <p>{slipStrings.state(orderStateLabel(order.state))}</p>
        </div>
      </header>

      <section
        aria-labelledby="slip-customer-title"
        className="mt-4 grid grid-cols-1 gap-x-8 gap-y-1 font-sans-ar text-label sm:grid-cols-2 print:grid-cols-2"
      >
        <h2
          id="slip-customer-title"
          className="font-naskh text-h2 font-bold text-ink sm:col-span-2 print:col-span-2"
        >
          {slipStrings.customerTitle}
        </h2>
        <dl className="flex gap-2">
          <dt className="font-semibold text-ink">
            {slipStrings.customerName}:
          </dt>
          <dd>{order.name ?? "—"}</dd>
        </dl>
        <dl className="flex gap-2">
          <dt className="font-semibold text-ink">
            {slipStrings.customerPhone}:
          </dt>
          <dd
            dir={order.phone ? "ltr" : undefined}
            className={order.phone ? "font-sans-latin" : undefined}
          >
            {order.phone ?? slipStrings.customerDeleted}
          </dd>
        </dl>
        <dl className="flex gap-2">
          <dt className="font-semibold text-ink">
            {slipStrings.customerCity}:
          </dt>
          <dd>{order.city ?? "—"}</dd>
        </dl>
        <dl className="flex gap-2 sm:col-span-2 print:col-span-2">
          <dt className="font-semibold text-ink">
            {slipStrings.customerNote}:
          </dt>
          <dd>{order.note?.trim() ? order.note : slipStrings.noNote}</dd>
        </dl>
      </section>

      <table className="mt-4 w-full border-collapse font-sans-ar text-label">
        <caption className="sr-only">{slipStrings.itemsTitle}</caption>
        <thead>
          <tr className="border-b border-ink print:border-ink">
            <th scope="col" className="py-1 text-start">
              {slipStrings.columnBook}
            </th>
            <th scope="col" className="py-1 text-start">
              {slipStrings.columnQuantity}
            </th>
            <th scope="col" className="py-1 text-start">
              {slipStrings.columnUnit}
            </th>
            <th scope="col" className="py-1 text-start">
              {slipStrings.columnLine}
            </th>
          </tr>
        </thead>
        <tbody>
          {order.lineItems.map((line, index) => (
            <tr
              key={`${order.id}-${index}`}
              className="border-b border-frame print:border-ink"
            >
              <td className="py-1">{line.title}</td>
              <td className="py-1">{line.quantity}</td>
              <td className="py-1">{money(line.unitPriceCentimes)}</td>
              <td className="py-1">{money(line.lineTotalCentimes)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t-2 border-ink print:border-ink">
            <th scope="row" colSpan={3} className="py-2 text-start text-body">
              {slipStrings.total}
            </th>
            <td className="py-2 text-body font-bold">
              {money(order.totalCentimes)}
            </td>
          </tr>
        </tfoot>
      </table>

      <p className="mt-2 font-sans-ar text-meta text-ink-muted">
        {slipStrings.totalHint}
      </p>

      <footer className="mt-6 border-t border-frame pt-3 font-sans-ar text-meta text-ink-muted print:border-ink">
        <p>
          {slipStrings.shop} —{" "}
          <a
            href={slipStrings.shopPhoneHref}
            className="font-semibold text-brand-700 underline underline-offset-2"
          >
            {slipStrings.shopPhone}
          </a>
        </p>
        <p>
          <a
            href={slipStrings.shopWhatsappHref}
            className="text-brand-700 underline underline-offset-2"
          >
            {slipStrings.shopWhatsapp}
          </a>
        </p>
      </footer>

      <div className="mt-6 flex flex-wrap gap-3 print:hidden">
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900"
        >
          {slipStrings.print}
        </button>
        <a
          href="/admin/orders"
          className="inline-flex min-h-14 items-center border border-frame px-5 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500 hover:bg-brand-50"
        >
          {slipStrings.back}
        </a>
      </div>
    </article>
  );
}
