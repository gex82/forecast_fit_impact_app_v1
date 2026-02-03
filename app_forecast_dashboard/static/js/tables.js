window.initSortableTables = () => {
  document.querySelectorAll("th[data-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const table = th.closest("table");
      if (!table) return;
      const idx = Array.from(th.parentNode.children).indexOf(th);
      const asc = th.dataset.asc !== "true";
      th.dataset.asc = asc.toString();
      const rows = Array.from(table.tBodies[0].rows);
      rows.sort((a, b) => {
        const av = a.cells[idx].innerText.trim();
        const bv = b.cells[idx].innerText.trim();
        const an = parseFloat(av.replace(/[^0-9.-]/g, ""));
        const bn = parseFloat(bv.replace(/[^0-9.-]/g, ""));
        const bothNum = !Number.isNaN(an) && !Number.isNaN(bn);
        if (bothNum) return asc ? an - bn : bn - an;
        return asc ? av.localeCompare(bv) : bv.localeCompare(av);
      });
      rows.forEach((row) => table.tBodies[0].appendChild(row));
    });
  });
};
