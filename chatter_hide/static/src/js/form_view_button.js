/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";
import { useService } from "@web/core/utils/hooks";
import { FormRenderer } from "@web/views/form/form_renderer";
import { onMounted } from "@odoo/owl";

// Patch the FormController to toggle chatter visibility
patch(FormController.prototype, "sale_order", {
    setup() {
        this._super.apply();
        this.action = useService("action");

        setTimeout(() => {
            const chatter = document.querySelector(".oe_chatter");
            const button = document.querySelector("#history_btn");

            if (chatter && button) {
                chatter.style.display = "none";
                button.querySelector("span").textContent = "Show Log Note";
                localStorage.setItem("hide_chatter", "true");
            }
        }, 100);
    },

    buttonClicked() {
        const recordId = this.props.resId;
        const chatter = document.querySelector(".oe_chatter");
        const button = document.querySelector("#history_btn");

        if (recordId && chatter && button) {
            if (chatter.style.display === "none") {
                chatter.style.display = "";
                button.querySelector("span").textContent = "Hide Log Note";
                localStorage.setItem("hide_chatter", "false");
            } else {
                chatter.style.display = "none";
                button.querySelector("span").textContent = "Show Log Note";
                localStorage.setItem("hide_chatter", "true");
            }
        }
    }
});

// Patch the FormRenderer
patch(FormRenderer.prototype, "sale_order_renderer_patch", {
    setup() {
        this._super.apply();

        // Trigger code after the component is mounted (DOM is ready)
        onMounted(() => {
            const chatter = document.querySelector(".oe_chatter");
            console.log("✅ Form view rendered! Chatter found:", chatter);
            if (chatter) {
                chatter.style.display = "none";  // ✅ Hide the chatter
            }
        });
    },
});
