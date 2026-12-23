/* TestMap Global UI Scripts — Sidebar, Project Switcher, CSRF & Inline Status Updates */

(function () {
  "use strict";

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  window.TestMapAPI = {
    async postJson(url, payload) {
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": getCsrfToken(),
        },
        body: JSON.stringify(payload || {}),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || data.ok === false) {
        throw new Error(data.error || "Request failed");
      }
      return data;
    },
  };

  // Mobile sidebar drawer
  const sidebar = document.getElementById("tmSidebar");
  const toggleBtn = document.getElementById("tmSidebarToggle");
  const backdrop = document.getElementById("tmDrawerBackdrop");

  function closeDrawer() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("show");
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("show");
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeDrawer);
  }

  // Topbar active project switcher
  const switcherForm = document.getElementById("tmProjectSwitcherForm");
  const switcherSelect = document.getElementById("tmProjectSwitcher");
  if (switcherForm && switcherSelect) {
    switcherSelect.addEventListener("change", function () {
      switcherForm.submit();
    });
  }

  // Inline test execution status selector
  document.querySelectorAll(".js-exec-status-select").forEach(function (selectEl) {
    selectEl.addEventListener("change", async function () {
      const tcId = selectEl.getAttribute("data-tc-id");
      const newStatus = selectEl.value;
      selectEl.disabled = true;
      try {
        const result = await window.TestMapAPI.postJson(`/test-cases/${tcId}/status`, {
          execution_status: newStatus,
        });
        const badge = document.querySelector(`[data-exec-badge="${tcId}"]`);
        if (badge) {
          badge.textContent = result.test_case.execution_status;
          badge.className = "tm-badge " + executionBadgeClass(result.test_case.execution_status);
        }
        const passEl = document.getElementById("tmLivePassRate");
        const progEl = document.getElementById("tmLiveProgressRate");
        if (passEl && result.execution) {
          passEl.textContent = result.execution.execution_pass_rate + "%";
        }
        if (progEl && result.execution) {
          progEl.textContent = result.execution.execution_progress_rate + "%";
        }
      } catch (err) {
        alert("Unable to update execution status: " + err.message);
      } finally {
        selectEl.disabled = false;
      }
    });
  });

  function executionBadgeClass(status) {
    const s = (status || "").toLowerCase();
    if (s === "passed") return "tm-badge-sage";
    if (s === "failed") return "tm-badge-crimson";
    if (s === "blocked") return "tm-badge-amber";
    return "tm-badge-taupe";
  }
})();
