/** @odoo-module */

/**
 * Website Order Form — Add Line button handler + product name population.
 *
 * Clones the first line item, updates all names/indexes,
 * binds product-select change handlers, and appends to #order-lines.
 */
document.addEventListener("DOMContentLoaded", () => {
    const addBtn = document.getElementById("add-line");
    if (!addBtn) return;

    // Bind change handler to existing selects
    document.querySelectorAll("#order-lines select.product-select").forEach((sel) => {
        bindProductSelect(sel);
    });

    addBtn.addEventListener("click", () => {
        const container = document.getElementById("order-lines");
        const lines = container.querySelectorAll(".line-item");
        const newIndex = lines.length;
        const firstLine = lines[0];

        const clone = firstLine.cloneNode(true);
        clone.dataset.index = newIndex;

        clone.querySelectorAll("input, select").forEach((el) => {
            for (const attr of el.getAttributeNames()) {
                const val = el.getAttribute(attr);
                if (typeof val === "string" && /_\d+$/.test(val)) {
                    el.setAttribute(attr, val.replace(/_\d+$/, `_${newIndex}`));
                }
            }
        });

        clone.querySelectorAll("input[type='number']").forEach((el) => {
            el.value = 1;
        });
        clone.querySelectorAll("input[type='hidden']").forEach((el) => {
            el.value = "";
        });
        const select = clone.querySelector("select.product-select");
        if (select) {
            select.selectedIndex = 0;
            bindProductSelect(select);
        }

        container.appendChild(clone);
    });
});

/**
 * Bind a change handler that populates the hidden name_X field
 * and unit_price_X field from the selected option's data attributes.
 */
function bindProductSelect(sel) {
    sel.addEventListener("change", () => {
        const idx = sel.dataset.index;
        const opt = sel.options[sel.selectedIndex];
        const nameInput = document.querySelector(`input[name="name_${idx}"]`);
        if (nameInput) nameInput.value = opt.dataset.name || "";
        const priceInput = document.querySelector(`input[name="unit_price_${idx}"]`);
        if (priceInput) priceInput.value = opt.dataset.price || 0;
    });
}
