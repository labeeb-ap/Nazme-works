odoo.define('website_naazme.wow_init', function (require) {
    'use strict';

    $(document).ready(function () {

        // Check if #wrapwrap exists
        const scrollContainerElement = document.querySelector('#wrapwrap');


        // Initialize WOW.js with a string selector
        var wow = new WOW({
            boxClass: 'wow',
            animateClass: 'animated',
            offset: 100,
            mobile: true,
            live: true,
            scrollContainer: scrollContainerElement ? '#wrapwrap' : null // String selector or null
        });
        wow.init();

        // Optional: Manual sync for debugging
        if (scrollContainerElement) {
            scrollContainerElement.addEventListener('scroll', function () {
                let scrollTop = scrollContainerElement.scrollTop;
                wow.sync();
            });
        }

        // Debug scroll position
        setInterval(function () {
            let scrollTop = scrollContainerElement ? scrollContainerElement.scrollTop : window.pageYOffset;
        }, 1000);
    });
});