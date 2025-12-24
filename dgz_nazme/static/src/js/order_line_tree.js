/* @odoo-module */

import { registry } from "@web/core/registry";

const actionRegistry = registry.category("actions");

function showOrderLinesAction(env, action) {
    const { order_id, order_lines } = action.params;

    console.log("Order Lines Received:", order_lines);
    console.log("Clicked Record ID:", order_id);

    // Ensure this runs only in the Sale Order list view and not inside modals
    if (!$(".o_list_view").length || $(".modal").length) {
        console.log("Not in Sale Order Tree View or inside a modal. Exiting...");
        return;
    }

    // Check if the order lines container exists
    let $container = $("#order-lines-container");
    if (!$container.length) {
        // Create container if not exists
        $container = $(`
            <div id="order-lines-container" class="p-2 border rounded bg-light">
                <h4>Order Lines</h4>
                <table class="table table-sm table-bordered">
                    <thead>
                        <tr>
                            <th>Number</th>
                            <th>Product</th>
                            <th>Qty</th>
                            <th>Product State</th>
                        </tr>
                    </thead>
                    <tbody></tbody>
                </table>
                <button class="btn btn-secondary btn-sm close-order-lines">Close</button>
            </div>
        `);
        $(".o_list_view").before($container); // Append it only in tree view

        // Close button functionality
        $container.on("click", ".close-order-lines", function () {
            $container.hide();
        });
    }

    // Clear previous data
    $container.find("tbody").empty();

    // Append order lines
    if (Array.isArray(order_lines) && order_lines.length > 0) {
        order_lines.forEach(line => {
            console.log("Adding order line:", line);
            $container.find("tbody").append(`
                <tr>
                    <td>${line.order_id}</td>
                    <td>${line.product}</td>
                    <td>${line.quantity}</td>
                    <td>${line.product_state}</td>
                </tr>
            `);
        });
    } else {
        $container.find("tbody").append(`
            <tr><td colspan="4" class="text-center text-muted">No order lines available</td></tr>
        `);
    }

    // Show the container
    $container.show();
    console.log("Order lines displayed at the top of Sale Order Tree View!");
}

// Register the action
actionRegistry.add("show_order_lines_js", showOrderLinesAction);