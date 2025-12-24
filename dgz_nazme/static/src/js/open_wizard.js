odoo.define('dgz_nazme.open_wizard.js', function (require) {
    "use strict";

    console.log("✅ JS file loaded: dgz_nazme.open_wizard.js"); // Check if file is loaded

    var rpc = require('web.rpc');
    var FormController = require('web.FormController');

    FormController.include({
        _onFieldChanged: function (event) {
            this._super.apply(this, arguments);
            console.log("🛠 Field changed:", event.data.changes); // Log field changes

            if (event.data.changes.show_popup) {
                console.log("📌 show_popup changed, opening popup...");
                this._openPopup();
            }
        },

        _openPopup: function () {
            console.log("📤 Sending RPC request to open wizard...");
            var self = this;
            rpc.query({
                model: 'sale.order',
                method: 'open_wizard',
                args: [[this.model.get(this.handle).data.id]]
            }).then(function (action) {
                console.log("✅ Wizard action received:", action);
                self.do_action(action);
            }).catch(function (error) {
                console.error("❌ RPC Error:", error);
            });
        }
    });
});
