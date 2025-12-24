/** @odoo-module **/
import core from 'web.core';
import rpc from 'web.rpc';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';

var qweb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'AccountantApprovalSystrayDropdown',
    events: {
        'click .o_MessagingMenu_toggler': '_onClick',
    },

    _onClick: function (ev) {
        ev.stopPropagation();
        let dropBox = $('#systray_notif_accountant_approval');

        // Hide all other systray dropdowns
        $('.o_MessagingMenu_dropdownMenu').not(dropBox).hide();

        if (dropBox.is(':visible')) {
            dropBox.hide();
            $(document.body).off('click', this._onBodyClick.bind(this)); // Remove event listener when closing
        } else {
            dropBox.show();
            // Fetch Sale Orders in Done State using the custom Python method
            rpc.query({
                model: 'sale.order',
                method: 'get_done_sale_orders',
                args: [],
            }).then((result) => {
                $('.accountant_systray_notification').html(
                    qweb.render("AccountantApprovalSystrayDetails", { sale_orders: result })
                );
            });

            // Attach event listener to close dropdown when clicking outside
            $(document.body).on('click', this._onBodyClick.bind(this));
        }
    },

    _onBodyClick: function (event) {
        if (!$(event.target).closest('#systray_notif_accountant_approval').length &&
            !$(event.target).closest('.o_MessagingMenu_toggler').length) {
            $('#systray_notif_accountant_approval').hide();
            $(document.body).off('click', this._onBodyClick.bind(this)); // Remove event listener after hiding
        }
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;
