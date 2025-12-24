/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import rpc from 'web.rpc';

var qweb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
    },

    start: function () {
        this._super();
        this._updateCount(); // Initial update when the widget is loaded
        this.updateInterval = setInterval(this._updateCount.bind(this), 10000); // Update every 5 seconds
    },

    willDestroy: function () {
        this._super();
        clearInterval(this.updateInterval);
    },

    _updateCount: function () {
        var self = this;
        rpc.query({
            model: 'sale.order',
            method: 'get_notification',
            args: [],
        })
        .then(function (data) {
            let size = data.length;
            $('.systray_notification').html(qweb.render("SystrayDetails", { datas: data }));
            $('.o_Menu_counter').text(size);
        })
        .catch(function (error) {
            console.error('Error fetching data:', error);
        });
    },

    _onClick: function(ev) {
        var self = this;

        rpc.query({
            model: 'sale.order',
            method: 'get_notification',
            args: []
        })
        .then(function (data) {
            let size = data.length;
            $('.systray_notification').html(qweb.render("SystrayDetails", { datas: data }));
            $('.o_Menu_counter').text(size);

            // Attach event listener to notification records
            $('.systray_notification .user-item').off('click').on('click', function () {
                var saleOrderId = $(this).attr('data-id');

                if (saleOrderId) {
                    // Redirect to Sale Order Form View
                    self.do_action({
                        type: "ir.actions.act_window",
                        res_model: "sale.order",
                        res_id: parseInt(saleOrderId, 10),
                        views: [[false, "form"]],
                        target: "current"
                    });

                    // Hide dropdown menu after click
                    $('#systray_notif').hide();
                }
            });
        })
        .catch(function (error) {
            console.error('Error fetching data on click:', error);
        });

        let dropBox = $(ev.currentTarget.parentElement).find('#systray_notif');
        dropBox.toggle();

        document.addEventListener('mouseup', function(e) {
            var systray_notif = document.getElementById('systray_notif');
            var hide_icon = document.querySelector(".o_MessagingMenu_toggler");
            if (systray_notif && !systray_notif.contains(e.target) && (!hide_icon || !hide_icon.contains(e.target))) {
                systray_notif.style.display = 'none';
            }
        });
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
