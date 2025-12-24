odoo.define('announcement.announcement', function(require) {
    "use strict";

    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');

    var _t = core._t;

    function getDismissedOrders() {
        var userId = session.uid;
        return JSON.parse(localStorage.getItem('dismissed_orders_' + userId) || '[]');
    }

    function addDismissedOrder(orderId) {
        var userId = session.uid;
        var dismissedOrders = getDismissedOrders();

        if (!dismissedOrders.includes(orderId)) {
            dismissedOrders.push(orderId);
            localStorage.setItem('dismissed_orders_' + userId, JSON.stringify(dismissedOrders));

            rpc.query({
                model: 'sale.order',
                method: 'dismiss_order_for_user',
                args: [[orderId]],
            }).then(function(response) {
                console.log("User successfully added to dismissed order:", orderId);
            }).catch(function(error) {
                console.error("Failed to update dismissed order:", error);
            });
        }
    }

    function fetchAndDisplayOrders() {
        var elements = document.getElementsByClassName("o_navbar");
        if (elements.length === 0) {
            return;
        }

        rpc.query({
            model: 'sale.order',
            method: 'get_new_orders',
            args: [],
        }).then(function(orders) {
            if (orders && Array.isArray(orders)) {
                var dismissedOrders = getDismissedOrders();

                orders.forEach(function(order) {
                    if (dismissedOrders.includes(order.id) || document.getElementById('announcement_' + order.id)) {
                        return;
                    }

                    var announcementDiv = document.createElement('div');
                    announcementDiv.id = 'announcement_' + order.id;
                    announcementDiv.textContent = 'New Sale Order: ' + order.name;
                    announcementDiv.style.color = '#FFFFFF';
                    announcementDiv.style.backgroundColor = 'rgb(32 139 199)';
                    announcementDiv.style.width = '350px';
                    announcementDiv.style.textAlign = 'center';
                    announcementDiv.style.padding = '22px';
                    announcementDiv.style.position = 'fixed';
                    announcementDiv.style.top = '50%';
                    announcementDiv.style.left = '50%';
                    announcementDiv.style.transform = 'translate(-50%, -50%)';
                    announcementDiv.style.zIndex = '1000';
                    announcementDiv.style.borderRadius = '10px';
                    announcementDiv.style.boxShadow = '0px 4px 6px rgba(0, 0, 0, 0.1)';

                    var closeButton = document.createElement('button');
                    closeButton.textContent = 'Close';
                    closeButton.style.position = 'absolute';
                    closeButton.style.top = '18px';
                    closeButton.style.right = '13px';
                    closeButton.style.padding = '5px 19px';
                    closeButton.style.background = '#FFFFFF';
                    closeButton.style.color = 'rgb(38 21 21)';
                    closeButton.style.border = 'none';
                    closeButton.style.borderRadius = '5px';
                    closeButton.style.cursor = 'pointer';
                    closeButton.addEventListener('click', function() {
                        addDismissedOrder(order.id);
                        var elementToRemove = document.getElementById('announcement_' + order.id);
                        if (elementToRemove) {
                            elementToRemove.remove();
                        }
                    });

                    announcementDiv.appendChild(closeButton);
                    elements[0].appendChild(announcementDiv);
                });
            } else {
                console.error('Invalid response from server:', orders);
            }
        }).catch(function(error) {
            console.error("Failed to fetch orders:", error);
        });
    }
    setInterval(fetchAndDisplayOrders, 1000);
});
