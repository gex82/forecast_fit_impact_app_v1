window.initTooltips = () => {
  const tooltip = document.createElement("div");
  tooltip.style.position = "fixed";
  tooltip.style.padding = "6px 10px";
  tooltip.style.background = "#1A1A1A";
  tooltip.style.border = "1px solid #333";
  tooltip.style.borderRadius = "8px";
  tooltip.style.fontSize = "12px";
  tooltip.style.color = "#fff";
  tooltip.style.pointerEvents = "none";
  tooltip.style.opacity = 0;
  tooltip.style.transition = "opacity 0.15s ease";
  document.body.appendChild(tooltip);

  document.querySelectorAll("[data-tooltip]").forEach((el) => {
    el.addEventListener("mouseenter", (e) => {
      tooltip.textContent = el.getAttribute("data-tooltip");
      tooltip.style.opacity = 1;
    });
    el.addEventListener("mousemove", (e) => {
      tooltip.style.left = e.clientX + 12 + "px";
      tooltip.style.top = e.clientY + 12 + "px";
    });
    el.addEventListener("mouseleave", () => {
      tooltip.style.opacity = 0;
    });
  });
};
