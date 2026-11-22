/*
 * Minimal first-page summary viewer (Story 1.7).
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
    if (canvas) canvas.hidden = false;
    try {
      window.parent.postMessage({ type: "summary-ready" }, "*");
    } catch (_) {
      /* non-fatal */
    }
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
        return pdf.getPage(1);
      })
      .then(function (page) {
        var dpr = window.devicePixelRatio || 1;
        var base = page.getViewport({ scale: 1 });
        var fit = Math.min((window.innerWidth - 32) / base.width, 1.5);
        var viewport = page.getViewport({ scale: fit * dpr });

        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        canvas.style.width = Math.ceil(viewport.width / dpr) + "px";
        canvas.style.height = Math.ceil(viewport.height / dpr) + "px";

        return page
          .render({
            canvasContext: canvas.getContext("2d"),
            viewport: viewport,
          })
          .promise;
      })
      .then(ready)
      .catch(fail);
  } catch (problem) {
    fail(problem);
  }
})();
