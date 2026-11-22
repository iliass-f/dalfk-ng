import type { Route } from "./+types/home";

export function meta(_args: Route.MetaArgs) {
  return [
    { title: "دار الأفق — الكتب القانونية" },
    {
      name: "description",
      content: "فهرس دار الأفق للكتب القانونية: الطبعة الحالية، المخزون، والسعر.",
    },
  ];
}

export default function Home() {
  return (
    <main id="main" className="mx-auto max-w-3xl p-4 pt-16">
      <h1 className="text-3xl font-bold text-brand-500">دار الأفق</h1>
      <p className="mt-4 text-lg">
        الأساس جاهز. تُبنى الواجهة العامة هنا ابتداءً من القصة 1.4.
      </p>
    </main>
  );
}
