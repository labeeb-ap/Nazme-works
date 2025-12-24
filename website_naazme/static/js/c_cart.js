odoo.define('website_naazme.custom_cart', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');

    publicWidget.registry.CustomAddToCart = publicWidget.Widget.extend({
        selector: '#customAddToCart',
        events: {
            'click': '_onClickAddToCart'
        },

        _onClickAddToCart: function () {
            const tshirt_id = $('#product_id').val();
            const qty = 1;
            const customization_ids = [];

            $('.customization-option:checked').each(function () {
                customization_ids.push($(this).data('product-id'));
            });

            $.post('/shop/add_custom_shirt', {
                tshirt_id: tshirt_id,
                qty: qty,
                'customization_ids[]': customization_ids
            }).then(() => {
                window.location.href = '/shop/cart';
            });
        }
    });

    return publicWidget.registry.CustomAddToCart;
});
