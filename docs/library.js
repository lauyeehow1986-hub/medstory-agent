(function () {
  "use strict";

  const studyFilter = document.getElementById("filter-study-type");
  const accessFilter = document.getElementById("filter-access");
  const langFilter = document.getElementById("filter-language");
  const statusFilter = document.getElementById("filter-review-status");
  const resetBtn = document.getElementById("btn-reset-filters");
  const statusEl = document.getElementById("library-filter-status");
  const cards = Array.from(document.querySelectorAll(".guide-card"));

  if (!cards.length) return;

  function applyFilters() {
    const studyVal = studyFilter ? studyFilter.value : "all";
    const accessVal = accessFilter ? accessFilter.value : "all";
    const langVal = langFilter ? langFilter.value : "all";
    const statusVal = statusFilter ? statusFilter.value : "all";

    let visibleCount = 0;
    for (const card of cards) {
      const cardStudy = card.getAttribute("data-study-type") || "";
      const cardAccess = card.getAttribute("data-access") || "";
      const cardLangs = (card.getAttribute("data-languages") || "").split(/\s+/).filter(Boolean);
      const cardStatus = card.getAttribute("data-review-status") || "";

      const matchStudy = studyVal === "all" || cardStudy === studyVal;
      const matchAccess = accessVal === "all" || cardAccess === accessVal;
      const matchLang = langVal === "all" || cardLangs.includes(langVal);
      const matchStatus = statusVal === "all" || cardStatus === statusVal;

      const show = matchStudy && matchAccess && matchLang && matchStatus;
      card.hidden = !show;
      if (show) visibleCount += 1;
    }

    if (statusEl) {
      statusEl.textContent =
        visibleCount === cards.length
          ? `Showing all ${cards.length} verified patient guides`
          : `Showing ${visibleCount} of ${cards.length} verified patient guides`;
    }
  }

  for (const el of [studyFilter, accessFilter, langFilter, statusFilter]) {
    if (el) el.addEventListener("change", applyFilters);
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      for (const el of [studyFilter, accessFilter, langFilter, statusFilter]) {
        if (el) el.value = "all";
      }
      applyFilters();
    });
  }

  applyFilters();
})();
