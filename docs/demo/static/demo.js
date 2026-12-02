/* The demo's runs filter: every combination is a saved page; this opens the one chosen (the live dashboard asks
   its server instead). */
(function () {
  function slug(v) { return v.replace(/\//g, "--").replace(/[^A-Za-z0-9._-]/g, "-"); }
  function ready() {
    var form = document.querySelector("form.filter");
    if (!form) return;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var parts = [];
      ["cloud", "status", "subject"].forEach(function (k) {
        var el = form.elements[k];
        if (el && el.value) parts.push(k + "-" + slug(el.value));
      });
      window.location.href = "/demo/runs/" + (parts.length ? parts.join("_") + "/" : "");
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
