document.addEventListener("DOMContentLoaded", () => {
  const printBtn = document.getElementById("print-handout-btn");
  if (printBtn) {
    printBtn.addEventListener("click", () => {
      window.print();
    });
  }
});
