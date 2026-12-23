/* Interactive Traceability Matrix Modal & Live Confirm/Reject/Link Controls */

(function () {
  "use strict";

  const gridViewBtn = document.getElementById("tmBtnGridView");
  const listViewBtn = document.getElementById("tmBtnListView");
  const gridPane = document.getElementById("tmMatrixGridPane");
  const listPane = document.getElementById("tmMatrixListPane");

  if (gridViewBtn && listViewBtn && gridPane && listPane) {
    gridViewBtn.addEventListener("click", function () {
      gridPane.classList.remove("d-none");
      listPane.classList.add("d-none");
      gridViewBtn.classList.add("btn-primary");
      gridViewBtn.classList.remove("btn-outline-secondary");
      listViewBtn.classList.add("btn-outline-secondary");
      listViewBtn.classList.remove("btn-primary");
    });
    listViewBtn.addEventListener("click", function () {
      listPane.classList.remove("d-none");
      gridPane.classList.add("d-none");
      listViewBtn.classList.add("btn-primary");
      listViewBtn.classList.remove("btn-outline-secondary");
      gridViewBtn.classList.add("btn-outline-secondary");
      gridViewBtn.classList.remove("btn-primary");
    });
  }

  // Interactive Matrix Cell Inspector Modal
  const modalEl = document.getElementById("tmCellModal");
  if (!modalEl || typeof bootstrap === "undefined") return;
  const modal = new bootstrap.Modal(modalEl);

  const elTitle = document.getElementById("tmCellModalTitle");
  const elMeta = document.getElementById("tmCellModalMeta");
  const elNote = document.getElementById("tmCellReviewerNote");
  const btnConfirm = document.getElementById("tmCellConfirmBtn");
  const btnReject = document.getElementById("tmCellRejectBtn");
  const btnRemove = document.getElementById("tmCellRemoveBtn");

  let activeContext = null;

  document.querySelectorAll(".js-matrix-cell-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      activeContext = {
        btn: btn,
        projectId: btn.getAttribute("data-project-id"),
        reqId: btn.getAttribute("data-req-id"),
        tcId: btn.getAttribute("data-tc-id"),
        reqCode: btn.getAttribute("data-req-code"),
        tcCode: btn.getAttribute("data-tc-code"),
        mappingId: btn.getAttribute("data-mapping-id") || "",
        status: btn.getAttribute("data-status") || "unlinked",
        score: btn.getAttribute("data-score") || "",
        reason: btn.getAttribute("data-reason") || "",
      };

      elTitle.textContent = `${activeContext.reqCode} ↔ ${activeContext.tcCode}`;
      if (activeContext.status === "unlinked") {
        const badge = document.createElement("span");
        badge.className = "tm-badge tm-badge-taupe";
        badge.textContent = "Not Linked";
        elMeta.replaceChildren(badge, document.createTextNode(" Create a confirmed manual mapping between these items."));
        btnConfirm.textContent = "Confirm Coverage Link";
        btnReject.classList.add("d-none");
        btnRemove.classList.add("d-none");
      } else {
        const pct = activeContext.score ? `${Math.round(parseFloat(activeContext.score) * 100)}% similarity` : "Manual";
        const statusBadge = document.createElement("span");
        statusBadge.className = "tm-badge tm-badge-amber";
        statusBadge.textContent = activeContext.status.replace("_", " ");
        const pctStrong = document.createElement("strong");
        pctStrong.textContent = pct;
        elMeta.replaceChildren(
          statusBadge,
          document.createTextNode(" "),
          pctStrong,
          document.createTextNode(" — " + (activeContext.reason || "Traceability link"))
        );
        btnConfirm.textContent = "Confirm Coverage";
        btnReject.classList.remove("d-none");
        btnRemove.classList.remove("d-none");
      }
      elNote.value = "";
      modal.show();
    });
  });

  async function applyMatrixChange(action) {
    if (!activeContext) return;
    try {
      if (action === "confirm") {
        if (activeContext.mappingId) {
          await window.TestMapAPI.postJson("/coverage/mapping/confirm", {
            mapping_id: activeContext.mappingId,
            note: elNote.value,
          });
        } else {
          await window.TestMapAPI.postJson("/coverage/mapping/create", {
            project_id: activeContext.projectId,
            requirement_id: activeContext.reqId,
            test_case_id: activeContext.tcId,
            note: elNote.value,
          });
        }
      } else if (action === "reject" && activeContext.mappingId) {
        await window.TestMapAPI.postJson("/coverage/mapping/reject", {
          mapping_id: activeContext.mappingId,
          note: elNote.value,
        });
      } else if (action === "remove" && activeContext.mappingId) {
        await window.TestMapAPI.postJson("/coverage/mapping/delete", {
          mapping_id: activeContext.mappingId,
        });
      }
      modal.hide();
      window.location.reload();
    } catch (err) {
      alert("Unable to update traceability mapping: " + err.message);
    }
  }

  if (btnConfirm) btnConfirm.addEventListener("click", () => applyMatrixChange("confirm"));
  if (btnReject) btnReject.addEventListener("click", () => applyMatrixChange("reject"));
  if (btnRemove) btnRemove.addEventListener("click", () => applyMatrixChange("remove"));
})();
