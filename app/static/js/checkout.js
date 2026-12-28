/* ShopSphere checkout payment method selector */
(function () {
  "use strict";

  function syncPaymentPanels() {
    const checked = document.querySelector('input[name="payment_method"]:checked');
    const method = checked ? checked.value : "CARD";

    document.querySelectorAll("[data-payment-card]").forEach(function (card) {
      card.classList.toggle("active", card.getAttribute("data-payment-card") === method);
    });

    const upiPanel = document.getElementById("ss-panel-upi");
    const cardPanel = document.getElementById("ss-panel-card");
    const codPanel = document.getElementById("ss-panel-cod");

    if (upiPanel) upiPanel.classList.toggle("d-none", method !== "UPI");
    if (cardPanel) cardPanel.classList.toggle("d-none", method !== "CARD");
    if (codPanel) codPanel.classList.toggle("d-none", method !== "COD");
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll('input[name="payment_method"]').forEach(function (radio) {
      radio.addEventListener("change", syncPaymentPanels);
    });
    document.querySelectorAll("[data-payment-card]").forEach(function (card) {
      card.addEventListener("click", function () {
        const input = card.querySelector('input[type="radio"]');
        if (input) {
          input.checked = true;
          syncPaymentPanels();
        }
      });
    });
    syncPaymentPanels();
  });
})();
