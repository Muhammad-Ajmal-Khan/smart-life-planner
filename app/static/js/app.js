/**
 * SMART LIFE PLANNER — Client-Side Interactive Engine (Vanilla ES6 JavaScript)
 * Features:
 * 1. Mobile Navigation Drawer Toggle
 * 2. Show/Hide Password Accessibility Toggle
 * 3. Client-Local Date Auto-Population (YYYY-MM-DD in Pakistan/Client Local Timezone)
 * 4. Delete Confirmation Modal Dialog
 * 5. Live 5-Category Trip Cost Estimator, Feasibility Checker & Auto-Optimizer
 * 6. Interactive Homepage & Trip Option Calculator
 * 7. Dynamic SVG Donut Chart Renderer for Category Spending Proportions
 */

document.addEventListener("DOMContentLoaded", () => {
  initMobileNav();
  initPasswordToggles();
  initClientLocalDates();
  initDeleteConfirmations();
  initLiveTripEstimator();
  initQuickTripPreviewCalculator();
  initCategoryDonutChart();
});

/**
 * 1. Mobile Navigation Drawer
 */
function initMobileNav() {
  const toggleBtn = document.getElementById("navToggleBtn");
  const navLinks = document.getElementById("navLinksContainer");
  if (!toggleBtn || !navLinks) return;

  toggleBtn.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("is-open");
    toggleBtn.setAttribute("aria-expanded", String(isOpen));
  });
}

/**
 * 2. Password Show / Hide Button
 */
function initPasswordToggles() {
  const buttons = document.querySelectorAll("[data-toggle-password]");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      if (input.type === "password") {
        input.type = "text";
        btn.textContent = "Hide";
      } else {
        input.type = "password";
        btn.textContent = "Show";
      }
    });
  });
}

/**
 * 3. Client-Local YYYY-MM-DD Date Population
 * Prevents UTC midnight day-shift bugs for Pakistan Standard Time (UTC+5).
 */
function initClientLocalDates() {
  const dateInputs = document.querySelectorAll("input[type='date'][data-default-today='true']");
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  const localIsoDate = `${year}-${month}-${day}`;

  dateInputs.forEach((input) => {
    if (!input.value) {
      input.value = localIsoDate;
    }
  });
}

/**
 * 4. Accessible Delete Confirmation Modal
 */
function initDeleteConfirmations() {
  const modal = document.getElementById("confirmDeleteModal");
  const modalMessage = document.getElementById("confirmDeleteMessage");
  const confirmForm = document.getElementById("confirmDeleteForm");
  const cancelBtn = document.getElementById("cancelDeleteBtn");

  document.querySelectorAll("[data-confirm-delete]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      const actionUrl = btn.getAttribute("data-action-url");
      const label = btn.getAttribute("data-item-label") || "this record";

      if (modal && confirmForm) {
        e.preventDefault();
        confirmForm.setAttribute("action", actionUrl);
        if (modalMessage) {
          modalMessage.textContent = `Are you sure you want to permanently delete ${label}? This action cannot be undone.`;
        }
        modal.classList.add("is-active");
      } else {
        if (!window.confirm(`Are you sure you want to delete ${label}?`)) {
          e.preventDefault();
        }
      }
    });
  });

  if (cancelBtn && modal) {
    cancelBtn.addEventListener("click", () => {
      modal.classList.remove("is-active");
    });
  }
}

/**
 * Format number as PKR currency using Intl.NumberFormat('en-PK')
 */
function formatPKR(amount) {
  const num = Number(amount) || 0;
  return "PKR " + new Intl.NumberFormat("en-PK", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

/**
 * 5. Live 5-Category Trip Cost Estimator & Feasibility Indicator
 */
function initLiveTripEstimator() {
  const estimatorForm = document.getElementById("tripEstimateForm");
  if (!estimatorForm) return;

  const inputs = estimatorForm.querySelectorAll(".estimate-cat-input");
  const totalDisplay = document.getElementById("liveEstimatedTotal");
  const varianceDisplay = document.getElementById("liveFeasibilityVariance");
  const badgeDisplay = document.getElementById("liveFeasibilityBadge");
  const budgetCap = parseFloat(estimatorForm.getAttribute("data-budget-cap") || "0");

  function recalculate() {
    let total = 0;
    inputs.forEach((inp) => {
      const val = parseFloat(inp.value);
      if (!isNaN(val) && val >= 0) {
        total += val;
      }
    });

    if (totalDisplay) {
      totalDisplay.textContent = formatPKR(total);
    }

    const diff = budgetCap - total;
    if (varianceDisplay && badgeDisplay) {
      if (diff >= 0) {
        badgeDisplay.className = "badge badge-emerald";
        badgeDisplay.textContent = "WITHIN BUDGET";
        varianceDisplay.className = "font-mono text-emerald";
        varianceDisplay.textContent = `+${formatPKR(diff)} buffer remaining`;
      } else {
        badgeDisplay.className = "badge badge-red";
        badgeDisplay.textContent = "OVER BUDGET";
        varianceDisplay.className = "font-mono text-danger";
        varianceDisplay.textContent = `-${formatPKR(Math.abs(diff))} over cap`;
      }
    }
  }

  inputs.forEach((inp) => inp.addEventListener("input", recalculate));
  recalculate();
}

/**
 * 6. Interactive Homepage & Destination Quick Trip Budget Preview Calculator
 */
function initQuickTripPreviewCalculator() {
  const calcContainer = document.getElementById("quickTripCalculator");
  if (!calcContainer) return;

  const destSelect = document.getElementById("qcDestination");
  const daysInput = document.getElementById("qcDays");
  const travelersInput = document.getElementById("qcTravelers");
  const styleSelect = document.getElementById("qcStyle");
  const transportSelect = document.getElementById("qcTransport");
  const resultTotal = document.getElementById("qcResultTotal");
  const resultPerPerson = document.getElementById("qcResultPerPerson");
  const resultBreakdown = document.getElementById("qcResultBreakdown");

  async function updatePreview() {
    const slug = destSelect ? destSelect.value : "hunza-valley";
    const days = daysInput ? parseInt(daysInput.value || "5", 10) : 5;
    const travelers = travelersInput ? parseInt(travelersInput.value || "2", 10) : 2;
    const style = styleSelect ? styleSelect.value : "standard";
    const transport = transportSelect ? transportSelect.value : "bus";

    try {
      const params = new URLSearchParams({
        destination: slug,
        days: String(Math.max(1, days)),
        travelers: String(Math.max(1, travelers)),
        style,
        transport,
      });
      const res = await fetch(`/api/v1/trip-calculator?${params.toString()}`);
      if (!res.ok) return;
      const data = await res.json();
      if (resultTotal) resultTotal.textContent = formatPKR(data.total_estimated_pkr);
      if (resultPerPerson) resultPerPerson.textContent = `${formatPKR(data.per_person_pkr)} / traveler`;
      if (resultBreakdown && data.breakdown) {
        resultBreakdown.textContent = `Transport: ${formatPKR(data.breakdown.Transport)} | Stay & Food: ${formatPKR(Number(data.breakdown.Accommodation) + Number(data.breakdown.Food))} | Activities: ${formatPKR(data.breakdown.Activities)}`;
      }
    } catch (_) {
      // Fallback silent if offline
    }
  }

  [destSelect, daysInput, travelersInput, styleSelect, transportSelect].forEach((el) => {
    if (el) el.addEventListener("change", updatePreview);
    if (el) el.addEventListener("input", updatePreview);
  });

  updatePreview();
}

/**
 * 7. Dynamic SVG Donut Chart for Dashboard Category Proportions
 */
function initCategoryDonutChart() {
  const svg = document.getElementById("categoryDonutSvg");
  if (!svg) return;

  const rawData = svg.getAttribute("data-categories");
  if (!rawData) return;

  let items = [];
  try {
    items = JSON.parse(rawData);
  } catch (_) {
    return;
  }

  const palette = [
    "#14532D", "#16A34A", "#D97706", "#0284C7",
    "#7C3AED", "#DC2626", "#0D9488", "#EA580C", "#475569"
  ];

  const radius = 60;
  const circumference = 2 * Math.PI * radius;
  let accumulatedPercent = 0;

  // Clear existing dynamic segments
  svg.querySelectorAll(".donut-segment").forEach((el) => el.remove());

  items.forEach((item, idx) => {
    const pct = parseFloat(item.share_percent) || 0;
    if (pct <= 0) return;

    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    const strokeLength = (pct / 100) * circumference;
    const offset = circumference - (accumulatedPercent / 100) * circumference;

    circle.setAttribute("class", "donut-segment");
    circle.setAttribute("cx", "80");
    circle.setAttribute("cy", "80");
    circle.setAttribute("r", String(radius));
    circle.setAttribute("fill", "transparent");
    circle.setAttribute("stroke", palette[idx % palette.length]);
    circle.setAttribute("stroke-width", "22");
    circle.setAttribute("stroke-dasharray", `${strokeLength} ${circumference}`);
    circle.setAttribute("stroke-dashoffset", String(offset));
    circle.setAttribute("transform", "rotate(-90 80 80)");

    svg.appendChild(circle);
    accumulatedPercent += pct;
  });
}
