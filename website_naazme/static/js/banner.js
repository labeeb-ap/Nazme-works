odoo.define('website_naazme.carousel', function (require) {
    'use strict';
    var publicWidget = require('web.public.widget');

    publicWidget.registry.WebsiteCarousel = publicWidget.Widget.extend({
        selector: '#carouselExample',
        start: function () {
            console.log('Carousel widget initialized');
            this._fetchBanners();
            return this._super.apply(this, arguments);
        },
        _fetchBanners: function () {
            var self = this;
            this._rpc({
                route: '/website_naazme/get_carousel_banners',
                params: {}
            }).then(function (response) {
                if (response.status === 'success') {
                    console.log('Banners fetched:', response.banners);
                    self._renderBanners(response.banners);
                } else {
                    console.error('Error fetching banners:', response.message);
                }
            }).catch(function (error) {
                console.error('RPC error:', error);
            });
        },
        _renderBanners: function (banners) {
            var $carouselInner = this.$('.carousel-inner');
            $carouselInner.empty(); // Clear existing content
            banners.forEach(function (banner, index) {
                var $item = $('<div>').addClass('carousel-item' + (index === 0 ? ' active' : ''));
                var $img = $('<img>').addClass('d-block w-100')
                                     .attr('src', banner.image || '/web/static/img/placeholder.png')
                                     .attr('alt', banner.name)
                                     .on('error', function () {
                                         $(this).attr('src', '/web/static/img/placeholder.png');
                                     });
                var $caption = $('<div>').addClass('carousel-caption d-none d-md-block')
                                         .append($('<h5>').text(banner.name))
                                         .append($('<p>').text(banner.description));
                if (banner.url) {
                    $item.wrapInner($('<a>').attr('href', banner.url));
                }
                $item.append($img).append($caption);
                $carouselInner.append($item);
            });
            // Initialize or reinitialize Bootstrap carousel
            this.$el.carousel({
                interval: 5000, // Match data-bs-interval
                ride: 'carousel'
            });
        }
    });

    console.log('Carousel widget registered');
    return publicWidget.registry.WebsiteCarousel;
});