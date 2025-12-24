/** @odoo-module **/

import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import rpc from 'web.rpc';
import session from 'web.session';

var qweb = core.qweb;

const SystrayCustomerDeliveryWidget = Widget.extend({
    template: 'SystrayCustomerDeliveryDropdown',
    events: {
        'click .o_CustomerDeliveryMenu_toggler': '_onClick',
    },

    start: function () {
        this._super.apply(this, arguments);
        this._fetchDeliveryCount(); // Fetch delivery count on start
        this._startPolling(); // Start polling for updates
    },

    _startPolling: function () {
        var self = this;
        this.pollingInterval = setInterval(function () {
            self._fetchDeliveryCount();
        }, 5000);
    },

    _fetchDeliveryCount: function () {
        var self = this;
        rpc.query({
            model: 'mrp.production',
            method: 'get_ready_for_delivery',
            args: [], // Fetch for current customer
        }).then(function (data) {
            const badge = $('#notification_badge_customer_delivery');
            const count = data.length;
            badge.text(count);
            if (count > 0) {
                badge.show();
            } else {
                badge.hide();
            }
        }).catch(function (err) {
            console.error('Error fetching delivery count:', err);
        });
    },

    _onClick: function (ev) {
        ev.preventDefault();
        var self = this;

        rpc.query({
            model: 'mrp.production',
            method: 'get_ready_for_delivery',
            args: [],
        }).then(function (data) {
            const deliveryData = { data: data };
            $('.systray_customer_delivery_notification').html(
                qweb.render("SystrayCustomerDeliveryDetails", { delivery_data: deliveryData })
            );
            const dropBox = $('#systray_customer_delivery_notif');
            dropBox.toggle();
        });
    },
});

SystrayMenu.Items.push(SystrayCustomerDeliveryWidget);
export default SystrayCustomerDeliveryWidget;
