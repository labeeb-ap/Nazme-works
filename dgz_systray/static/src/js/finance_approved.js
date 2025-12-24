/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
const rpc = require('web.rpc');

var qweb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'fin_IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
    },

    start: function () {
        this._super.apply(this, arguments);
        this.$el.show();  // Show systray for all users
        this._updateNotificationCount();

        // Event listeners
        $(document).on('click', '.finance_systray_item', this._onClickRecord.bind(this));
        $(document).on('click', this._onDocumentClick.bind(this));

        // Auto-refresh notifications every 2 seconds
        setInterval(() => {
            this._updateNotificationCount();
        }, 10000);
    },

    _onClick: function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        let dropBox = $(ev.currentTarget.parentElement).find('#fin_systray_notif');

        $('.o-dropdown-menu').hide();
        dropBox.toggle();

        rpc.query({
            model: 'sale.order',
            method: 'get_approved_quotes',
        }).then((data) => {
            console.log("Fetched Data:", data);
            $('.finance_systray_notification').html(qweb.render("finance_SystrayDetails", { 'finance_approved_datas': data }));
        }).catch((error) => {
            console.error("Error fetching sale orders:", error);
        });
    },

    _updateNotificationCount: function () {
        rpc.query({
            model: 'sale.order',
            method: 'get_approved_quotes',
        }).then((data) => {
            let count = data.length;
            console.log("Notification Count:", count);

            // Ensure badge always displays a count
            $('.systray_badge').text(count).show();
        }).catch((error) => {
            console.error("Error updating notification count:", error);
        });
    },

    _onClickRecord: function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        let saleOrderId = $(ev.currentTarget).attr('data-id');

        if (saleOrderId) {
            $('.o-dropdown-menu').hide(); // Hide dropdown before redirecting
            this.do_action({
                type: 'ir.actions.act_window',
                res_model: 'sale.order',
                res_id: parseInt(saleOrderId, 10),
                views: [[false, 'form']],
                target: 'current'
            });
        } else {
            console.error("Error: Sale Order ID not found!");
        }
    },

    _onDocumentClick: function (ev) {
        if (!$(ev.target).closest('.o-dropdown, .o-dropdown-menu').length) {
            $('.o-dropdown-menu').hide();
        }
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
