/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';

var qweb = core.qweb;
const rpc = require('web.rpc');

const SystrayWidget = Widget.extend({
    template: 'Op_IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
    },

    start: function () {
        this._super.apply(this, arguments);
        this._updateNotificationCount();
        $(document).on('click', '.operation_systray_item', this._onClickRecord.bind(this));
        $(document).on('click', this._onDocumentClick.bind(this));

        // Auto refresh every 2 seconds
        setInterval(() => {
            this._updateNotificationCount();
        }, 10000);
    },

    _onClick: function (ev) {
        ev.preventDefault();
        ev.stopPropagation();

        let dropBox = $(ev.currentTarget.parentElement).find('#op_systray_notif');

        // Hide all other systray dropdowns before showing this one
        $('.o-dropdown-menu').hide();

        // Toggle dropdown display
        if (dropBox.is(':visible')) {
            dropBox.hide();
            return;
        }

        dropBox.show();

        // Fetch approved sale orders from Python
        rpc.query({
            model: 'sale.order',
            method: 'get_op_manager_approved_quotes',
        }).then((data) => {
            console.log("Fetched Data:", data);
            $('.operation_systray_notification').html(qweb.render("operation_SystrayDetails", { 'operation_approved_datas': data }));
        }).catch((error) => {
            console.error("Error fetching sale orders:", error);
        });
    },

    _updateNotificationCount: function () {
        rpc.query({
            model: 'sale.order',
            method: 'get_op_manager_approved_quotes',
        }).then((data) => {
            let count = data.length;
            console.log("Notification Count:", count);

            // Always show count, even if it's 0
            $('.op_systray_badge').text(count).show();
        }).catch((error) => {
            console.error("Error updating notification count:", error);
        });
    },

    _onClickRecord: function (ev) {
        ev.preventDefault();
        ev.stopPropagation();

        let saleOrderId = $(ev.currentTarget).attr('data-id'); // Get the Sale Order ID
        console.log("Redirecting to Sale Order ID:", saleOrderId);

        if (saleOrderId) {
         $('#op_systray_notif').hide();
            this.do_action({
                type: 'ir.actions.act_window',
                res_model: 'sale.order',
                res_id: parseInt(saleOrderId, 10),  // Ensure it's an integer
                views: [[false, 'form']],
                target: 'current'  // Open in the same tab
            });
        } else {
            console.error("Error: Sale Order ID not found!");
        }
    },

    _onDocumentClick: function (ev) {
        // Hide dropdown if clicked outside
        if (!$(ev.target).closest('.o_MessagingMenu').length) {
            $('#op_systray_notif').hide();
        }
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
