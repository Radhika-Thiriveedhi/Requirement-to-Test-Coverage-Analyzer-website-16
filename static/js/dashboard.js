/* Dashboard & Analytics Bootstrapping */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const root = document.querySelector("[data-chart-project-id]");
    if (root && window.TestMapCharts) {
      const pid = root.getAttribute("data-chart-project-id");
      if (pid) {
        window.TestMapCharts.loadAndRender(pid);
      }
    }
  });
})();
