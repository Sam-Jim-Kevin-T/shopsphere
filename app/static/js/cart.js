/* ShopSphere dynamic shopping cart controller */
(function () {
  "use strict";

  function apiRequest(url, payload) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": window.ShopSphere.getCsrfToken(),
        "Accept": "application/json"
      },
      body: JSON.stringify(payload || {})
    }).then(function (res) {
      if (res.status === 401 || res.redirected) {
        window.location.href = "/auth/login?next=" + encodeURIComponent(window.location.pathname);
        return null;
      }
      return res.json().then(function (data) {
        return { ok: res.ok, status: res.status, data: data };
      });
    });
  }

  function bindAddToCartButtons() {
    document.querySelectorAll("[data-add-to-cart]").forEach(function (button) {
      button.addEventListener("click", function () {
        const productId = Number(button.getAttribute("data-product-id"));
        const qtySelector = button.getAttribute("data-qty-input");
        let quantity = 1;
        if (qtySelector) {
          const input = document.querySelector(qtySelector);
          quantity = input ? Math.max(1, parseInt(input.value, 10) || 1) : 1;
        }

        const originalText = button.textContent;
        button.disabled = true;
        button.textContent = "Adding...";

        apiRequest("/api/cart/add", { product_id: productId, quantity: quantity })
          .then(function (result) {
            if (!result) return;
            if (result.data && result.data.cart) {
              window.ShopSphere.updateNavbarCartBadge(result.data.cart.item_count);
            }
            window.ShopSphere.showToast(
              (result.data && result.data.message) || "Updated bag.",
              !result.ok
            );
          })
          .catch(function () {
            window.ShopSphere.showToast("Could not update your bag. Please try again.", true);
          })
          .finally(function () {
            button.disabled = false;
            button.textContent = originalText;
          });
      });
    });
  }

  function renderCartPage(cart) {
    const tbody = document.getElementById("ss-cart-tbody");
    const emptyState = document.getElementById("ss-cart-empty");
    const activeLayout = document.getElementById("ss-cart-layout");
    if (!tbody || !emptyState || !activeLayout) return;

    window.ShopSphere.updateNavbarCartBadge(cart.item_count);

    if (!cart.items || cart.items.length === 0) {
      activeLayout.classList.add("d-none");
      emptyState.classList.remove("d-none");
      return;
    }

    activeLayout.classList.remove("d-none");
    emptyState.classList.add("d-none");

    tbody.innerHTML = "";
    cart.items.forEach(function (item) {
      const tr = document.createElement("tr");
      tr.setAttribute("data-product-id", String(item.product_id));

      const tdProduct = document.createElement("td");
      tdProduct.innerHTML =
        '<div class="d-flex align-items-center gap-3">' +
          '<img class="ss-cart-thumb" src="/static/images/products/' + encodeURIComponent(item.image_filename) + '" alt="">' +
          '<div>' +
            '<a class="fw-semibold d-block" href="/products/' + encodeURIComponent(item.slug) + '"></a>' +
            '<small class="text-muted"></small>' +
          '</div>' +
        '</div>';
      tdProduct.querySelector("img").alt = item.name;
      tdProduct.querySelector("a").textContent = item.name;
      tdProduct.querySelector("small").textContent = item.category_name + " · SKU " + item.sku;

      const tdUnit = document.createElement("td");
      tdUnit.textContent = window.ShopSphere.formatCurrency(item.unit_price);

      const tdQty = document.createElement("td");
      tdQty.innerHTML =
        '<div class="ss-qty-stepper">' +
          '<button type="button" aria-label="Decrease quantity" data-qty-delta="-1">&minus;</button>' +
          '<span data-qty-value>' + item.quantity + '</span>' +
          '<button type="button" aria-label="Increase quantity" data-qty-delta="1">+</button>' +
        '</div>';

      const tdTotal = document.createElement("td");
      tdTotal.className = "fw-semibold text-end";
      tdTotal.textContent = window.ShopSphere.formatCurrency(item.line_total);

      const tdAction = document.createElement("td");
      tdAction.className = "text-end";
      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn btn-sm btn-link text-muted p-0";
      removeBtn.textContent = "Remove";
      removeBtn.addEventListener("click", function () {
        sendCartRemove(item.product_id);
      });
      tdAction.appendChild(removeBtn);

      tdQty.querySelectorAll("[data-qty-delta]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          const delta = parseInt(btn.getAttribute("data-qty-delta"), 10);
          const nextQty = item.quantity + delta;
          sendCartUpdate(item.product_id, nextQty);
        });
      });

      tr.appendChild(tdProduct);
      tr.appendChild(tdUnit);
      tr.appendChild(tdQty);
      tr.appendChild(tdTotal);
      tr.appendChild(tdAction);
      tbody.appendChild(tr);
    });

    const elCount = document.getElementById("ss-summary-item-count");
    const elSub = document.getElementById("ss-summary-subtotal");
    const elTax = document.getElementById("ss-summary-tax");
    const elShip = document.getElementById("ss-summary-shipping");
    const elTotal = document.getElementById("ss-summary-total");

    if (elCount) elCount.textContent = String(cart.item_count);
    if (elSub) elSub.textContent = window.ShopSphere.formatCurrency(cart.subtotal);
    if (elTax) elTax.textContent = window.ShopSphere.formatCurrency(cart.tax_amount);
    if (elShip) {
      elShip.textContent = cart.shipping_amount === 0
        ? "Complimentary"
        : window.ShopSphere.formatCurrency(cart.shipping_amount);
    }
    if (elTotal) elTotal.textContent = window.ShopSphere.formatCurrency(cart.total_amount);
  }

  function sendCartUpdate(productId, quantity) {
    apiRequest("/api/cart/update", { product_id: productId, quantity: quantity })
      .then(function (result) {
        if (!result) return;
        if (result.data && result.data.cart) {
          renderCartPage(result.data.cart);
        }
        if (!result.ok) {
          window.ShopSphere.showToast(result.data.message || "Unable to update quantity.", true);
        }
      })
      .catch(function () {
        window.ShopSphere.showToast("Failed to update quantity.", true);
      });
  }

  function sendCartRemove(productId) {
    apiRequest("/api/cart/remove", { product_id: productId })
      .then(function (result) {
        if (!result) return;
        if (result.data && result.data.cart) {
          renderCartPage(result.data.cart);
        }
        window.ShopSphere.showToast(result.data.message || "Item removed.", !result.ok);
      })
      .catch(function () {
        window.ShopSphere.showToast("Failed to remove item.", true);
      });
  }

  function bindServerRenderedCartControls() {
    document.querySelectorAll("[data-cart-row]").forEach(function (row) {
      const productId = Number(row.getAttribute("data-product-id"));
      const qtySpan = row.querySelector("[data-qty-value]");
      row.querySelectorAll("[data-qty-delta]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          const currentQty = qtySpan ? parseInt(qtySpan.textContent, 10) : 1;
          const delta = parseInt(btn.getAttribute("data-qty-delta"), 10);
          sendCartUpdate(productId, currentQty + delta);
        });
      });
      const removeBtn = row.querySelector("[data-remove-item]");
      if (removeBtn) {
        removeBtn.addEventListener("click", function () {
          sendCartRemove(productId);
        });
      }
    });

    const clearBtn = document.getElementById("ss-clear-cart-btn");
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        apiRequest("/api/cart/clear", {}).then(function (result) {
          if (!result) return;
          renderCartPage(result.data.cart);
          window.ShopSphere.showToast("Your bag has been cleared.");
        });
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    bindAddToCartButtons();
    bindServerRenderedCartControls();
  });
})();
