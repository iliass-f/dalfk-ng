/*
 * All-pages summary viewer (Story 1.7 — amended 2026-11-23, accompanying
 * session fix). The original build rendered only page 1 ("minimal first-page
 * viewer"); the legacy ground truth serves the complete summary scan, and the
 * dress-rehearsal comparison (legacy sommaire_Y9afEcl.pdf vs /books/legacy-2127/)
 * showed the truncation. Every page is now rendered, stacked in reading order,
 * with page 1 first so the fast first paint holds.
 *
 * Loaded only inside the book page's sandboxed iframe. The pdf.js build is the
 * pinned 2.16.x legacy line copied to /pdfjs at build time; the PDF is the
 * already-watermarked file the catalog serves. Failure is reported in plain
 * Arabic and posted to the parent so the reader can offer its own fallback.
 */
(function () {
  "use strict";

  var status = document.getElementById("status");
  var canvas = document.getElementById("page");
  var error = document.getElementById("error");
  var stage = document.getElementById("stage");

  function fail(message) {
    if (status) status.hidden = true;
    if (canvas) canvas.hidden = true;
    if (error) error.hidden = false;
    try {
      window.parent.postMessage(
        { type: "summary-error", message: String(message || "unknown") },
        "*",
      );
    } catch (_) {
      /* the parent may be unavailable; the inline fallback is still visible */
    }
  }

  function ready() {
    if (status) status.hidden = true;
    try {
      window.parent.postMessage({ type: "summary-ready" }, "*");
    } catch (_) {
      /* non-fatal */
    }
  }

  function renderPage(pdf, pageNumber, target) {
    return pdf.getPage(pageNumber).then(function (page) {
      var dpr = window.devicePixelRatio || 1;
      var base = page.getViewport({ scale: 1 });
      var fit = Math.min((window.innerWidth - 32) / base.width, 1.5);
      var viewport = page.getViewport({ scale: fit * dpr });

      var el = target || canvas;
      el.width = Math.ceil(viewport.width);
      el.height = Math.ceil(viewport.height);
      el.style.width = Math.ceil(viewport.width / dpr) + "px";
      el.style.height = Math.ceil(viewport.height / dpr) + "px";

      return page
        .render({
          canvasContext: el.getContext("2d"),
          viewport: viewport,
        })
        .promise;
    });
  }

  try {
    var params = new URLSearchParams(window.location.search);
    var file = params.get("file");
    if (!file || file.indexOf("/media/") !== 0 || file.indexOf("..") !== -1) {
      fail("invalid summary path");
      return;
    }
    if (!window.pdfjsLib) {
      fail("pdf.js unavailable");
      return;
    }

    window.pdfjsLib.GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.js";

    window.pdfjsLib
      .getDocument({ url: file, withCredentials: false })
      .promise.then(function (pdf) {
        var total = pdf.numPages;
        // Page 1 renders into the existing canvas: the first paint the reader
        // gates its "ready" state on stays as fast as before.
        return renderPage(pdf, 1)
          .then(function () {
            ready();
            // The remaining pages append beneath page 1 in reading order; a
            // page that fails to render is skipped rather than discarding the
            // pages the visitor can already read.
            var rest = [];
            for (var n = 2; n <= total; n++) {
              rest.push(n);
            }
            return rest.reduce(function (chain, n) {
              return chain.then(function () {
                var next = document.createElement("canvas");
                next.setAttribute("aria-label", "صفحة " + n);
                stage.appendChild(next);
                return renderPage(pdf, n, next).catch(function (problem) {
                  stage.removeChild(next);
                  if (window.console) window.console.warn(problem);
                });
              });
            }, Promise.resolve());
          });
      })
      .catch(fail);
  } catch (problem) {
    fail(problem);
  }
})();
