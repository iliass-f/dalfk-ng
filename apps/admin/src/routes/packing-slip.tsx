import { redirect, useLoaderData } from "react-router";

import { PackingSlip } from "../components/packing-slip";
import { ApiError, apiFetch } from "../lib/api";
import type { LedgerOrder } from "../lib/admin-types";
import { ErrorPanel } from "./root";

/**
 * Story 5.7 — the slip route. Any order, any state or day: the loader reads
 * one order through the session-gated admin API and the page is a plain
 * document the print stylesheet can render chrome-free.
 */
export async function packingSlipLoader({
  params,
}: {
  params: { orderId?: string };
}) {
  try {
    return await apiFetch<LedgerOrder>(`/api/admin/orders/${params.orderId}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

export function PackingSlipRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function PackingSlipHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-3xl" aria-busy="true">
      <div className="h-8 w-48 bg-paper-tint" />
      <div className="mt-4 h-40 w-full border border-frame bg-paper-tint" />
    </div>
  );
}

export default function PackingSlipRoute() {
  const order = useLoaderData<typeof packingSlipLoader>();
  return <PackingSlip order={order} />;
}
