// Shared top navigation: open/close menus on click and keyboard, phone menu toggle,
// and mark the menu that contains the current page. Markup: tools/site-nav.html.
(function () {
    var nav = document.querySelector('.gnav');
    if (!nav) return;
    var items = Array.prototype.slice.call(nav.querySelectorAll('.gnav-item'));
    var toggle = nav.querySelector('.gnav-toggle');

    function closeAll(except) {
        items.forEach(function (it) {
            if (it === except) return;
            it.classList.remove('open');
            it.querySelector('.gnav-top').setAttribute('aria-expanded', 'false');
        });
    }

    items.forEach(function (it) {
        var btn = it.querySelector('.gnav-top');
        btn.addEventListener('click', function (e) {
            e.stopPropagation();
            var open = !it.classList.contains('open');
            closeAll(it);
            it.classList.toggle('open', open);
            btn.setAttribute('aria-expanded', open ? 'true' : 'false');
        });
    });

    if (toggle) {
        toggle.addEventListener('click', function (e) {
            e.stopPropagation();
            var open = !nav.classList.contains('open');
            nav.classList.toggle('open', open);
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            toggle.textContent = open ? 'Close' : 'Menu';
        });
    }

    document.addEventListener('click', function (e) {
        if (!nav.contains(e.target)) closeAll(null);
    });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeAll(null);
    });

    // Highlight the menu holding the current page (same path, ignoring index.html).
    var here = location.pathname.replace(/index\.html$/, '');
    nav.querySelectorAll('.gnav-menu a').forEach(function (a) {
        var url;
        try { url = new URL(a.getAttribute('href'), location.href); } catch (err) { return; }
        if (url.origin !== location.origin || url.hash) return;
        if (url.pathname.replace(/index\.html$/, '') === here) {
            a.setAttribute('aria-current', 'page');
            a.closest('.gnav-item').classList.add('current');
        }
    });
})();
