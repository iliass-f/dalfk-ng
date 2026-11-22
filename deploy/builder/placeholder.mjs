import { mkdir, writeFile } from "node:fs/promises";

// Placeholder for the Story 1.5 builder. It proves the compose stack serves a
// page from the web-static volume over local TLS before any catalog exists.
const target = "/srv/web-static";
const html = `<!doctype html>
<html lang="ar" dir="rtl">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>دار الأفق — قيد التجهيز</title>
  </head>
  <body>
    <main>
      <h1>دار الأفق</h1>
      <p>الموقع قيد التجهيز. هذه صفحة مؤقتة من حاوية البناء.</p>
    </main>
  </body>
</html>
`;

await mkdir(target, { recursive: true });
await writeFile(`${target}/index.html`, html, "utf8");
console.log(`placeholder written to ${target}/index.html`);
