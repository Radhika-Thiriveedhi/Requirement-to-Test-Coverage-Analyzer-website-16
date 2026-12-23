/* Zero-Blue Chart.js Renderers for Coverage, Categories, Execution & Version Trends */

(function () {
  "use strict";

  const PALETTE = {
    sage: "#3A5A40",
    sageSoft: "rgba(58, 90, 64, 0.82)",
    copper: "#B84A27",
    amber: "#B4690E",
    crimson: "#9E2A2B",
    taupe: "#8D8274",
    grid: "#EAE5DC",
    ink: "#4D4840",
  };

  window.TestMapCharts = {
    async loadAndRender(projectId) {
      if (!projectId || typeof Chart === "undefined") return;
      try {
        const res = await fetch(`/api/coverage/charts?project_id=${encodeURIComponent(projectId)}`);
        const data = await res.json();
        if (!data.ok) return;

        renderCoverageDonut(data.coverage_status);
        renderCategoryBars(data.by_category);
        renderExecutionChart(data.execution);
        renderTrendChart(data.snapshot_trend);
      } catch (err) {
        console.warn("Chart data failed to load:", err);
      }
    },
  };

  function renderCoverageDonut(statusCounts) {
    const canvas = document.getElementById("tmCoverageDonutChart");
    if (!canvas || !statusCounts) return;
    new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: ["Confirmed Covered", "Needs Review", "Suggested Only", "Uncovered"],
        datasets: [
          {
            data: [
              statusCounts.covered || 0,
              statusCounts.needs_review || 0,
              statusCounts.suggested || 0,
              statusCounts.uncovered || 0,
            ],
            backgroundColor: [PALETTE.sage, PALETTE.copper, PALETTE.amber, PALETTE.crimson],
            borderColor: "#ffffff",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "64%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: PALETTE.ink, boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }

  function renderCategoryBars(byCategory) {
    const canvas = document.getElementById("tmCategoryBarChart");
    if (!canvas || !Array.isArray(byCategory) || !byCategory.length) return;
    new Chart(canvas, {
      type: "bar",
      data: {
        labels: byCategory.map((c) => c.category),
        datasets: [
          {
            label: "Confirmed Covered",
            data: byCategory.map((c) => c.covered),
            backgroundColor: PALETTE.sage,
            borderRadius: 4,
          },
          {
            label: "Suggested / Review",
            data: byCategory.map((c) => (c.suggested || 0) + (c.needs_review || 0)),
            backgroundColor: PALETTE.amber,
            borderRadius: 4,
          },
          {
            label: "Uncovered",
            data: byCategory.map((c) => c.uncovered),
            backgroundColor: PALETTE.crimson,
            borderRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { stacked: true, grid: { display: false }, ticks: { color: PALETTE.ink } },
          y: {
            stacked: true,
            beginAtZero: true,
            ticks: { stepSize: 1, color: PALETTE.ink },
            grid: { color: PALETTE.grid },
          },
        },
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: PALETTE.ink, boxWidth: 12 },
          },
        },
      },
    });
  }

  function renderExecutionChart(execution) {
    const canvas = document.getElementById("tmExecutionChart");
    if (!canvas || !execution) return;
    new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: ["Passed", "Failed", "Blocked", "Not Run"],
        datasets: [
          {
            data: [
              execution.Passed || 0,
              execution.Failed || 0,
              execution.Blocked || 0,
              execution["Not Run"] || 0,
            ],
            backgroundColor: [PALETTE.sage, PALETTE.crimson, PALETTE.amber, PALETTE.taupe],
            borderColor: "#ffffff",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "60%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: PALETTE.ink, boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }

  function renderTrendChart(trend) {
    const canvas = document.getElementById("tmTrendChart");
    if (!canvas || !Array.isArray(trend) || !trend.length) return;
    new Chart(canvas, {
      type: "line",
      data: {
        labels: trend.map((s) => s.label),
        datasets: [
          {
            label: "Confirmed Coverage %",
            data: trend.map((s) => s.coverage),
            borderColor: PALETTE.sage,
            backgroundColor: "rgba(58, 90, 64, 0.12)",
            fill: true,
            tension: 0.25,
            pointRadius: 4,
          },
          {
            label: "Execution Pass Rate %",
            data: trend.map((s) => s.pass_rate),
            borderColor: PALETTE.copper,
            backgroundColor: "transparent",
            borderDash: [5, 4],
            tension: 0.25,
            pointRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { min: 0, max: 100, grid: { color: PALETTE.grid }, ticks: { color: PALETTE.ink } },
          x: { grid: { display: false }, ticks: { color: PALETTE.ink } },
        },
        plugins: {
          legend: { position: "bottom", labels: { color: PALETTE.ink, boxWidth: 12 } },
        },
      },
    });
  }
})();
