window.configureCharts = () => {
  if (!window.Chart) return;
  Chart.defaults.color = "#B3B3B3";
  Chart.defaults.font.family = "Source Sans 3, Segoe UI, sans-serif";
  Chart.defaults.plugins.legend.position = "bottom";
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.tooltip.backgroundColor = "#1A1A1A";
  Chart.defaults.plugins.tooltip.borderColor = "#333";
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.scales.grid.color = "rgba(255,255,255,0.08)";
  Chart.defaults.scales.ticks.color = "#B3B3B3";
};
