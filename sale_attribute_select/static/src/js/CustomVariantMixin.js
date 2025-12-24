odoo.define('sale_attribute_select.CustomVariantMixin', function (require) {
    'use strict';

    var VariantMixin = require('sale.VariantMixin');
    var rpc = require('web.rpc');

    VariantMixin.getSelectedVariantValues = function ($container) {
        var values = [];
        var unchangedValues = $container
            .find('div.oe_unchanged_value_ids')
            .data('unchanged_value_ids') || [];

        var variantsValuesSelectors = [
            'input.js_variant_change:checked',
            'select.js_variant_change'
        ];

        _.each($container.find(variantsValuesSelectors.join(', ')), function (el) {
            values.push(+$(el).val());
        });

        values = values.concat(unchangedValues);

        console.log("Selected Variant Values:", values);

        // Fetch stock for the selected variant
        VariantMixin.getSelectedVariantStock($container, values);

        return values;
    };

    VariantMixin.getSelectedVariantStock = function ($container, variantValues) {
        if (variantValues.length === 0) {
            $container.find(".onhand_quantity").text("N/A");
            return;
        }

        // Fetch product variant details
        rpc.query({
            model: 'product.product',
            method: 'search_read',
            args: [
                [['product_template_variant_value_ids', 'in', variantValues]],  // Filter based on variant values
                ['id', 'qty_available', 'name', 'product_template_variant_value_ids'] // Ensure the necessary field is fetched
            ],
        }).then(function (result) {
            if (result.length > 0) {
                // Find exact match: product must contain ALL selected variant values
                var matchingProduct = result.find(product =>
                    Array.isArray(product.product_template_variant_value_ids) &&
                    variantValues.every(value => product.product_template_variant_value_ids.includes(value))
                );

                if (matchingProduct) {
                    var stockQty = matchingProduct.qty_available;
                    var productName = matchingProduct.name;
                    console.log("Stock Quantity for Selected Variant:", stockQty);
                    console.log("Product Name:", productName);

                    // Update UI
                    $container.find(".onhand_quantity").text(stockQty);
                    $container.find(".product_name").text(productName);
                } else {
                    $container.find(".onhand_quantity").text("Out of Stock");
                    $container.find(".product_name").text("N/A");
                }
            } else {
                $container.find(".onhand_quantity").text("Out of Stock");
                $container.find(".product_name").text("N/A");
            }
        }).catch(function (err) {
            console.error("Error fetching product stock:", err);
            $container.find(".onhand_quantity").text("Error");
            $container.find(".product_name").text("Error");
        });
    };



    // Attach event listener when variant is changed
    $(document).on('change', '.js_variant_change', function () {
        var $container = $(this).closest('tr');  // Select the correct row
        VariantMixin.getSelectedVariantValues($container);
    });

    return VariantMixin;
});