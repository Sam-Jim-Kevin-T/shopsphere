/* ShopSphere shared Vanilla JS utilities */
(function () {
  "use strict";

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  function formatCurrency(value) {
    const symbol = (document.body.dataset.currencySymbol || "₹");
    const num = Number(value || 0);
    return symbol + num.toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function showToast(message, isError) {
    const stack = document.getElementById("ss-toast-stack");
    if (!stack || !message) return;

    const toast = document.createElement("div");
    toast.className = "ss-toast" + (isError ? " ss-toast-error" : "");
    toast.setAttribute("role", "status");
    toast.textContent = message;
    stack.appendChild(toast);

    window.setTimeout(function () {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.25s ease";
      window.setTimeout(function () {
        toast.remove();
      }, 260);
    }, 3200);
  }

  function updateNavbarCartBadge(count) {
    document.querySelectorAll("[data-cart-badge]").forEach(function (el) {
      el.textContent = String(count);
    });
  }

  window.ShopSphere = {
    getCsrfToken: getCsrfToken,
    formatCurrency: formatCurrency,
    showToast: showToast,
    updateNavbarCartBadge: updateNavbarCartBadge
  };
})();
