import { createBrowserRouter, redirect } from "react-router";

import BooksRoute, {
  BooksHydrateFallback,
  BooksRouteBoundary,
  booksLoader,
} from "./routes/books";
import LoginRoute, {
  LoginRouteBoundary,
  loginAction,
  loginLoader,
} from "./routes/login";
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
