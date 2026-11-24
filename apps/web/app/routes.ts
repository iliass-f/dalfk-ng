import {
  index,
  layout,
  route,
  type RouteConfig,
} from "@react-router/dev/routes";

/**
 * Public routes. Dynamic listing views use splat routes so that every
 * crawlable address (`/catalog/page/2`, `/categories/tax/stock/available`)
 * maps to a path the builder can emit as a static file. The sitemap and
 * robots file are resource routes outside the document layout.
 */
export default [
  layout("routes/public-layout.tsx", [
    index("routes/home.tsx"),
    route("books/:slug", "routes/book.tsx"),
    route("catalog/*", "routes/catalog.tsx"),
    route("categories", "routes/categories.tsx"),
    route("categories/*", "routes/category.tsx"),
    route("authors", "routes/authors.tsx"),
    route("authors/*", "routes/author.tsx"),
    route("about", "routes/about.tsx"),
    route("search", "routes/search.tsx"),
    route("checkout", "routes/checkout.tsx"),
    route("pages/:slug", "routes/page.tsx"),
  ]),
  route("sitemap.xml", "routes/sitemap.tsx"),
  route("robots.txt", "routes/robots.tsx"),
] satisfies RouteConfig;
