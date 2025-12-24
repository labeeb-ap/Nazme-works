/** @odoo-module **/

import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import session from 'web.session';
import rpc from 'web.rpc';

var qweb = core.qweb;

const SystrayDeliveryWidget = Widget.extend({
    template: 'SystrayDeliveryDropdown',
    events: {
        'click .o_MessagingMenu_toggler': '_onClick',
    },

    start: function () {
        this._super.apply(this, arguments);
        this._fetchPickingCount(); // Fetch record count on start
        this._startPolling(); // Start polling to update count periodically
    },

    _startPolling: function () {
        var self = this;

        // Set an interval to fetch the count every 5 seconds
        this.pollingInterval = setInterval(function () {
            self._fetchPickingCount();
        }, 10000); // Adjust the interval time as needed
    },

    _fetchPickingCount: function () {
        var self = this;
        var user = session.uid;

        // Fetch the count of records where the user is the collection agent
        rpc.query({
            model: 'collection.details',
            method: 'search_count',
           args: [[['collection_agent', '=', user], ['state', '=', 'pending']]],
        }).then(function (count) {
            // Update the badge with the record count
            let badge = $('#notification_badge_delivery');
            badge.text(count); // Show the count
            badge.show(); // Always display the badge, even if the count is 0
        }).catch(function (err) {
            console.error('Error fetching picking count:', err);
        });
    },

    _onClick: function (ev) {
        ev.preventDefault();
        var self = this;
        var user = session.uid;
        var today = new Date().toISOString().split('T')[0];

        // Fetch data from the stock.picking model
        rpc.query({
            model: 'collection.details',
            method: 'search_read',
        args: [
             [['collection_agent', '=', user], ['state', '=', 'pending']], // Removed the state filter
            ['id', 'name', 'scheduled_date','date_deadline', 'state','partner_id']
        ],
        }).then(function (data) {
            // Render the data in the dropdown
            self.pickings_data = { data: data };
            $('.systray_delivery_notification').html(qweb.render("SystrayDeliveryDetails", { pickings_data: self.pickings_data }));

            // Bind click events to records
            $('.systray_delivery_notification .delivery-record').on('click', function () {
                let recordId = $(this).data('id');
                self._redirectToRecord(recordId);
            });

            // Toggle dropdown visibility
            let dropBox = $('#systray_delivery_notif');
            if (dropBox.is(':visible')) {
                dropBox.hide();
            } else {
                dropBox.show().css('width', '350px');
                $(document.body).on('click', self._onBodyClick.bind(self));
            }

            // Update the badge count
            self._fetchPickingCount();
        });
    },

   _redirectToRecord: function (recordId) {
    // Hide the systray dropdown
    $('#systray_delivery_notif').hide();
    $(document.body).off('click', this._onBodyClick.bind(this)); // Unbind body click event

    // Redirect to the form view of the record
    this.do_action({
        type: 'ir.actions.act_window',
        res_model: 'collection.details',
        res_id: recordId,
        views: [[false, 'form']],
        target: 'current',
    });
},


    _onBodyClick: function (event) {
        if (!$(event.target).closest('#systray_delivery_notif').length && !$(event.target).closest('.o_MessagingMenu_toggler').length) {
            $('#systray_delivery_notif').hide();
            $(document.body).off('click', this._onBodyClick.bind(this));
        }
    },
});

SystrayMenu.Items.push(SystrayDeliveryWidget);
export default SystrayDeliveryWidget;
