/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";
const { onMounted } = owl;
var rpc = require('web.rpc');
var array = [];

// Patch the ListRenderer template to store and view pinned records
patch(ListRenderer.prototype, '/list_tree_pin_records/static/src/js/pin_records.js', {
    async pin_record(ev, record) {
        var row = $(ev.target).closest('tr')[0];
        var index = array.indexOf(record.resId);
        var pinIcon = $(ev.target); // Get the clicked icon

        // Check if the record is already pinned
        if (index !== -1) {
            row.style.background = 'white';
            delete array[index];
            $(row).next('.pinned-info').remove(); // Remove the additional info div

            // Change the icon back to "fa-caret-right"
            pinIcon.removeClass('fa-caret-down').addClass('fa-caret-right');

        } else {
            array.push(record.resId);

            // Fetch user role to check if they are an "Operation Manager"
            const isOperationManager = await this._isOperationManager();

            // Fetch order line details for the pinned sale order
            const orderLines = await this._fetchOrderLines(record.resId);

            // Generate table header
            let tableHeader = `
                <tr style="background: #d1e7fd;">
                    <th style="border: 1px solid #ccc; padding: 8px;">Product</th>
                    <th style="border: 1px solid #ccc; padding: 8px;">Quantity</th>
                    <th style="border: 1px solid #ccc; padding: 8px;">Product State</th>
            `;

            if (isOperationManager) {
                tableHeader += `
                    <th style="border: 1px solid #ccc; padding: 8px;">Purchase Vendor</th>
                    <th style="border: 1px solid #ccc; padding: 8px;">Production Vendor</th>
                `;
            }

            tableHeader += `</tr>`;

            // Generate table rows
            let tableRows = orderLines.map(line => `
                <tr>
                    <td style="border: 1px solid #ccc; padding: 8px;">${line.product_id[1]}</td>
                    <td style="border: 1px solid #ccc; padding: 8px;">${line.product_uom_qty}</td>
                    <td style="border: 1px solid #ccc; padding: 8px;">${line.product_state}</td>
                    ${isOperationManager ? `
                        <td style="border: 1px solid #ccc; padding: 8px;">${line.purchase_vendor_id ? line.purchase_vendor_id[1] : '-'}</td>
                        <td style="border: 1px solid #ccc; padding: 8px;">${line.production_vendor_id ? line.production_vendor_id[1] : '-'}</td>
                    ` : ''}
                </tr>
            `).join('');

            // If order lines exist, create a table, otherwise show "No Values"
            let contentHtml = orderLines.length > 0 ? `
                <table style="width:100%; border-collapse: collapse; margin-top: 5px;">
                    <thead>${tableHeader}</thead>
                    <tbody>${tableRows}</tbody>
                </table>
            ` : `<div style="padding: 8px; text-align: center; font-weight: bold; color: #ff0000;">No Products</div>`;

            // Append content (table or "No Values" message) after the pinned row
            var infoDiv = `<tr class="pinned-info">
                                <td colspan="100%" style="background: #f0f8ff; padding: 5px;">
                                    ${contentHtml}
                                </td>
                            </tr>`;
            $(row).after(infoDiv);

            // Change the icon to "fa-caret-down"
            pinIcon.removeClass('fa-caret-right').addClass('fa-caret-down');
        }

        // Save the pinned record in the database
        rpc.query({
            model: "pin.records",
            method: 'save_pin_record',
            args: [[parseInt(record.resId), record.resModel]],
        }).then(function (data) {});
    },

    /**
     * Fetch order lines for a given sale order ID.
     * @param {number} orderId - The ID of the sale order.
     * @returns {Array} - Array of order line details.
     */
    async _fetchOrderLines(orderId) {
        return await rpc.query({
            model: 'sale.order.line',
            method: 'search_read',
            args: [[['order_id', '=', orderId]], ['product_id', 'product_uom_qty', 'product_state', 'purchase_vendor_id', 'production_vendor_id']],
        });
    },

    /**
     * Check if the current logged-in user is an Operation Manager.
     * @returns {Boolean} - True if the user is in the 'Operation Manager' group, otherwise False.
     */
    async _isOperationManager() {
        const userGroups = await rpc.query({
            model: 'res.users',
            method: 'has_group',
            args: ['dgz_nazme.group_operation_manager'] // Replace with actual group XML ID
        });
        return userGroups;
    }
});
