/* Upload Center Drag-and-Drop Dropzones */

(function () {
  "use strict";

  document.querySelectorAll(".js-dropzone").forEach(function (zone) {
    const input = zone.querySelector('input[type="file"]');
    const meta = zone.querySelector(".js-file-meta");
    if (!input) return;

    function updateLabel(file) {
      if (!meta) return;
      if (!file) {
        meta.textContent = "No file chosen yet";
        return;
      }
      const sizeKb = Math.max(1, Math.round(file.size / 1024));
      meta.textContent = `Selected: ${file.name} (${sizeKb} KB)`;
    }

    zone.addEventListener("click", function (e) {
      if (e.target !== input) {
        input.click();
      }
    });

    input.addEventListener("change", function () {
      updateLabel(input.files && input.files[0]);
    });

    ["dragenter", "dragover"].forEach(function (evt) {
      zone.addEventListener(evt, function (e) {
        e.preventDefault();
        zone.classList.add("drag-over");
      });
    });

    ["dragleave", "drop"].forEach(function (evt) {
      zone.addEventListener(evt, function (e) {
        e.preventDefault();
        zone.classList.remove("drag-over");
      });
    });

    zone.addEventListener("drop", function (e) {
      const files = e.dataTransfer && e.dataTransfer.files;
      if (files && files.length) {
        input.files = files;
        updateLabel(files[0]);
      }
    });
  });
})();
