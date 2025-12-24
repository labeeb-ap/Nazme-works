odoo.define('branding_item.hide_chatter', function (require) {
    "use strict";

    var FormController = require('web.FormController');
    var rpc = require('web.rpc');

    FormController.include({
        renderButtons: function ($node) {
            this._super.apply(this, arguments);
            if (this.$buttons) {
                var self = this;
                this.$buttons.find('.toggle_chatter').on('click', function () {
                    var record_id = self.model.get(self.handle).data.id;

                    rpc.query({
                        model: 'sale.order',
                        method: 'button',
                        args: [[record_id]],
                    }).then(function () {
                        self.reload(); // Properly refreshes form view
                    });
                });
            }
        }
    });
});
