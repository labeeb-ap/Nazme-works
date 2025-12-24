odoo.define('dgz_nazme.chatter_hide', function (require) {
    "use strict";

    var Chatter = require('mail.Chatter'); // Ensure 'mail.Chatter' is the correct dependency
    var Widget = require('web.Widget');

    // Extend the Chatter widget
    Chatter.include({
        events: _.extend({}, Chatter.prototype.events, {
            'click .o_chatter_toggle_button': '_onToggleChatter',
        }),

        start: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function () {
                // Add a toggle button to the chatter
                self.$el.prepend(
                    '<div class="o_chatter_toggle_button" style="cursor: pointer; margin-bottom: 10px; text-align: right; padding: 5px; background-color: #f0f0f0; border-radius: 3px;">' +
                    '<i class="fa fa-comments"/> Toggle Chatter' +
                    '</div>'
                );
                console.log("Chatter Toggle Button Added!"); // Debugging
            });
        },

        _onToggleChatter: function (ev) {
            ev.preventDefault();
            this.$('.o_mail_thread').toggleClass('d-none'); // Toggle visibility of the chatter
            console.log("Chatter Toggled!"); // Debugging
        },
    });
});