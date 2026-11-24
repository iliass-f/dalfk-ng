import { createBrowserRouter, redirect } from "react-router";

import BooksRoute, {
  BooksHydrateFallback,
  BooksRouteBoundary,
  booksLoader,
} from "./routes/books";
import AccountsRoute, {
  AccountsHydrateFallback,
  AccountsRouteBoundary,
  accountsAction,
  accountsLoader,
} from "./routes/accounts";
import LoginRoute, {
  LoginRouteBoundary,
  loginAction,
  loginLoader,
} from "./routes/login";
import RecoverRoute, {
  RecoverRouteBoundary,
  recoverLoader,
} from "./routes/recover";
import StatsRoute, {
  StatsHydrateFallback,
  StatsRouteBoundary,
  statsLoader,
} from "./routes/stats";
import BackupsRoute, {
  BackupsHydrateFallback,
  BackupsRouteBoundary,
  backupsLoader,
} from "./routes/backups";
import OrdersRoute, {
  OrdersHydrateFallback,
  OrdersRouteBoundary,
  ordersLoader,
} from "./routes/orders";
import PackingSlipRoute, {
  PackingSlipHydrateFallback,
  PackingSlipRouteBoundary,
  packingSlipLoader,
} from "./routes/packing-slip";
import * as logout from "./routes/logout";
import RootRoute, {
  NotFoundRoute,
  RootHydrateFallback,
  RouteErrorBoundary,
  rootLoader,
} from "./routes/root";

/**
 * The admin router — react-router *declarative mode* inside an auth-gated SPA
 * (architecture decision, Story 2.2). Loaders are the server-state boundary:
 * the session, the books list and its pagination all arrive through them, so
 * no catalog data is ever copied into a client store.
 */
export const router = createBrowserRouter(
  [
    {
      path: "/login",
      Component: LoginRoute,
      loader: loginLoader,
      action: loginAction,
      ErrorBoundary: LoginRouteBoundary,
      HydrateFallback: RootHydrateFallback,
    },
    {
      path: "/recover",
      Component: RecoverRoute,
      loader: recoverLoader,
      ErrorBoundary: RecoverRouteBoundary,
      HydrateFallback: RootHydrateFallback,
    },
    {
      id: "root",
      path: "/",
      Component: RootRoute,
      loader: rootLoader,
      ErrorBoundary: RouteErrorBoundary,
      HydrateFallback: RootHydrateFallback,
      children: [
        { index: true, loader: () => redirect("/books") },
        {
          path: "books",
          Component: BooksRoute,
          loader: booksLoader,
          ErrorBoundary: BooksRouteBoundary,
          HydrateFallback: BooksHydrateFallback,
        },
        {
          path: "stats",
          Component: StatsRoute,
          loader: statsLoader,
          ErrorBoundary: StatsRouteBoundary,
          HydrateFallback: StatsHydrateFallback,
        },
        {
          path: "backups",
          Component: BackupsRoute,
          loader: backupsLoader,
          ErrorBoundary: BackupsRouteBoundary,
          HydrateFallback: BackupsHydrateFallback,
        },
        {
          path: "orders",
          Component: OrdersRoute,
          loader: ordersLoader,
          ErrorBoundary: OrdersRouteBoundary,
          HydrateFallback: OrdersHydrateFallback,
        },
        {
          path: "orders/:orderId/slip",
          Component: PackingSlipRoute,
          loader: packingSlipLoader,
          ErrorBoundary: PackingSlipRouteBoundary,
          HydrateFallback: PackingSlipHydrateFallback,
        },
        {
          path: "accounts",
          Component: AccountsRoute,
          loader: accountsLoader,
          action: accountsAction,
          ErrorBoundary: AccountsRouteBoundary,
          HydrateFallback: AccountsHydrateFallback,
        },
        {
          path: "books/:bookId",
          // The editor carries React Aria + react-hook-form; keep them out of
          // the login/list first load on the counter tablet.
          lazy: async () => {
            const module = await import("./routes/book-editor");
            return {
              Component: module.default,
              loader: module.bookEditorLoader,
              ErrorBoundary: module.BookEditorRouteBoundary,
              HydrateFallback: module.EditorHydrateFallback,
            };
          },
        },
        {
          path: "logout",
          loader: logout.loader,
          action: logout.action,
        },
        { path: "*", Component: NotFoundRoute },
      ],
    },
  ],
  { basename: "/admin" },
);
