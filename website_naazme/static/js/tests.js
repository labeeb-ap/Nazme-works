odoo.define('website_naazme.custom_quantity', function (require) {
    'use strict';
    var publicWidget = require('web.public.widget');

    publicWidget.registry.CustomQuantity = publicWidget.Widget.extend({
        selector: '#color-container',
        start: function () {
            console.log('CustomQuantity widget initialized');
            var $colorContainer = this.$el;
            console.log('Color container:', $colorContainer.length ? 'Found' : 'Not found');
            var $customAddToCart = $('#customAddToCart');
            var $addToCartUnbranded = $('#addToCartUnbranded');
            console.log('Branded button:', $customAddToCart.length ? 'Found' : 'Not found');
            console.log('Unbranded button:', $addToCartUnbranded.length ? 'Found' : 'Not found');
            this._initializeBlocks();
            var self = this;
            $('#add-more-color').on('click.custom_quantity', function (e) {
                e.preventDefault();
                console.log('Add more colors clicked');
                var $originalBlock = self.$('.prd-dtl-2').first();
                if (!$originalBlock.length) {
                    console.error('No .prd-dtl-2 block to clone');
                    return;
                }
                var $newBlock = $originalBlock.clone(true);
                $newBlock.find('input.qty-input').val(0);
                var $colorSelect = $newBlock.find('select[name="product_color"]');
                if ($colorSelect.length) {
                    $colorSelect.val($colorSelect.find('option:first').val());
                }
                var uniqueId = Date.now();
                $newBlock.find('#size-table').attr('id', 'size-table-' + uniqueId);
                $newBlock.find('tr#stock-row td').each(function () {
                    var oldId = $(this).attr('id');
                    if (oldId) {
                        $(this).attr('id', oldId + '-' + uniqueId);
                    }
                });
                self.$('#color-container').append($newBlock);
                self._initializeBlocks();
            });
            $customAddToCart.on('click.custom_quantity', function (ev) {
                self._addToCart(ev, true); // Branded: require customization
            });
            $addToCartUnbranded.on('click.custom_quantity', function (ev) {
                self._addToCart(ev, false); // Unbranded: skip customization
            });
            this._bindCartActions();
            return this._super.apply(this, arguments);
        },
        _initializeBlocks: function () {
            var self = this;
            this.$('.prd-dtl-2').each(function (index) {
                var $block = $(this);
                var $table = $block.find('[id^="size-table"]');
                var $colorSelect = $block.find('select[name="product_color"]');
                var productId = $table.data('product-id');
                console.log(`Block ${index}: Product ID: ${productId || 'Not found'}, Color select: ${$colorSelect.length ? 'Found' : 'Not found'}`);
                if (productId && $colorSelect.length) {
                    self._bindQuantityValidation($block);
                    var initialColorId = $colorSelect.val();
                    self._fetchStockData(productId, initialColorId, $block);
                    $colorSelect.on('change.custom_quantity', function () {
                        self._fetchStockData(productId, $(this).val(), $block);
                    });
                }
            });
        },
        _fetchStockData: function (productId, colorId, $block) {
            console.log(`Fetching stock: product_id=${productId}, color_id=${colorId}`);
            this._rpc({
                route: '/get_product_stock',
                params: { product_id: productId, color_id: colorId }
            }).then(function (response) {
                if (response.error) {
                    console.error('Stock fetch error:', response.error);
                    return;
                }
                this._updateStockRow(response, $block);
            }.bind(this));
        },
        _updateStockRow: function (stockData, $block) {
            var sizes = ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '4XL', '5XL'];
            var tableId = $block.find('[id^="size-table"]').attr('id');
            var uniqueId = tableId.replace('size-table', '').replace('-', '');
            sizes.forEach(function (size) {
                var element = $block.find('#stock-' + size + (uniqueId ? '-' + uniqueId : ''));
                if (element.length) {
                    element.text(stockData[size] !== undefined ? stockData[size] : 0);
                }
            });
        },
        _bindQuantityValidation: function ($block) {
            var tableId = $block.find('[id^="size-table"]').attr('id');
            var uniqueId = tableId.replace('size-table', '').replace('-', '');
            $block.find('.qty-input').on('change.custom_quantity', function () {
                var size = $(this).data('size');
                var qty = parseInt($(this).val()) || 0;
                var stock = parseInt($block.find('#stock-' + size + (uniqueId ? '-' + uniqueId : '')).text()) || 0;
                if (qty > stock) {
                    alert('Quantity for size ' + size + ' exceeds stock (' + stock + ').');
                    $(this).val(stock);
                }
            });
        },
        _addToCart: function (ev, requireCustomization) {
            ev.preventDefault();
            console.log(requireCustomization ? 'Branded add to cart clicked' : 'Unbranded add to cart clicked');
            var productId = this.$('#size-table').data('product-id');
            console.log('Product ID:', productId);
            if (!productId) {
                alert('Error: Product ID missing.');
                return;
            }
            var colorQuantities = [];
            this.$('.prd-dtl-2').each(function (index) {
                var $block = $(this);
                var colorId = $block.find('select[name="product_color"]').val();
                var quantities = {};
                $block.find('.qty-input').each(function () {
                    var size = $(this).data('size');
                    var qty = parseInt($(this).val()) || 0;
                    if (qty > 0) {
                        quantities[size] = qty;
                    }
                });
                if (Object.keys(quantities).length > 0 && colorId) {
                    colorQuantities.push({ color_id: colorId, quantities: quantities });
                }
            });
            console.log('Color quantities:', colorQuantities);

            if (colorQuantities.length === 0) {
                console.log('Error: No quantity selected');
                alert('Please select at least one quantity for the T-shirt.');
                return;
            }

            var printPositions = {};
            if (requireCustomization) {
                var positions = ['front', 'back', 'chest', 'arm_right', 'arm_left'];
                var classSelectors = ['.print-position', '.print-positon', '[name^="print_"]'];
                classSelectors.forEach(function (cls) {
                    console.log(`Trying selector: ${cls}`);
                    positions.forEach(function (position) {
                        var selector = cls === '[name^="print_"]' ? `input[name="print_${position}"]:checked` : `${cls} input[name="print_${position}"]:checked`;
                        var $selected = $(selector);
                        console.log(`Position: ${position}, Selector: ${selector}, Found: ${$selected.length}, Value:`, $selected.val());
                        if ($selected.length) {
                            printPositions[position] = $selected.val();
                        }
                    });
                });
                console.log('Collected print_positions:', printPositions);

                if (Object.keys(printPositions).length === 0) {
                    console.log('Error: No customization selected');
                    alert('Please select one embroidery or customization.');
                    return;
                }
            }

            var payload = {
                product_id: productId,
                color_quantities: colorQuantities,
                print_positions: printPositions
            };
            console.log('Payload:', JSON.stringify(payload, null, 2));
            this._rpc({
                route: '/shop/cart/custom_add',
                params: payload
            }).then(function (result) {
                console.log('Cart response:', result);
                if (result.error) {
                    alert('Error: ' + result.error);
                    return;
                }
                console.log('Redirecting to /shop/cart');
                window.location.href = '/shop/cart';
            }).catch(function (error) {
                console.error('RPC error:', error);
                alert('Failed to add to cart.');
            });
        },
        _bindCartActions: function () {
            var self = this;
            $('body').on('change', '.oe_cart .js_quantity', function () {
                var lineId = $(this).data('line-id');
                var qty = parseInt($(this).val()) || 0;
                if (lineId) {
                    self._updateCartLine(lineId, qty);
                }
            });
            $('body').on('click', '.oe_cart .remove_line', function (e) {
                e.preventDefault();
                var lineId = $(this).data('line-id');
                if (lineId) {
                    self._updateCartLine(lineId, 0);
                }
            });
        },
        _updateCartLine: function (lineId, qty) {
            this._rpc({
                route: '/shop/cart/update_json',
                params: { line_id: lineId, set_qty: qty }
            }).then(function (result) {
                if (result.error) {
                    alert('Error updating cart: ' + result.error);
                    return;
                }
                window.location.reload();
            });
        }
    });

    console.log('CustomQuantity widget registered');
    return publicWidget.registry.CustomQuantity;
});