/*
 * Rescale the y axis of trend charts to the data inside the visible x range.
 *
 * Plotly keeps the y range fixed when you drag the range slider or zoom along x,
 * so one extreme value (e.g. a hyperinflation year) squashes everything else.
 * This listens for x-range changes on every chart whose figure has
 * layout.meta.autoscale_y (set in plotting.world_bank_plot) and fits y to the
 * points currently in view. Dash loads every .js file in assets/ automatically.
 */
(function () {
    "use strict";

    var PAD = 0.05; // 5% headroom above and below the data

    function wantsAutoscale(gd) {
        var meta = gd.layout && gd.layout.meta;
        return !!(meta && meta.autoscale_y);
    }

    function visibleYRange(gd) {
        var xa = gd._fullLayout && gd._fullLayout.xaxis;
        if (!xa || !xa.range) return null;
        // On a log axis Plotly's range is in log10 units, and values <= 0 can't be shown
        var isLog = gd._fullLayout.yaxis && gd._fullLayout.yaxis.type === "log";
        function toAxis(y) {
            if (!isLog) return y;
            return y > 0 ? Math.log10(y) : NaN;
        }
        var x0 = Math.min(xa.range[0], xa.range[1]);
        var x1 = Math.max(xa.range[0], xa.range[1]);
        var lo = Infinity, hi = -Infinity;

        // Use _fullData: Plotly has decoded it there. gd.data can still hold the compact
        // {dtype, bdata} encoding that plotly.py (>= 6) sends, which isn't a plain array.
        (gd._fullData || []).forEach(function (trace) {
            if (trace.visible !== true) return;
            var xs = trace.x || [], ys = trace.y || [];
            for (var i = 0; i < xs.length; i++) {
                var x = Number(xs[i]), y = toAxis(Number(ys[i]));
                if (x >= x0 && x <= x1 && isFinite(y)) {
                    if (y < lo) lo = y;
                    if (y > hi) hi = y;
                }
            }
        });

        // Keep horizontal reference lines (e.g. the 0 line on current account) in view
        ((gd.layout && gd.layout.shapes) || []).forEach(function (s) {
            var y0 = toAxis(Number(s.y0));
            if (s.yref === "y" && s.y0 === s.y1 && isFinite(y0)) {
                lo = Math.min(lo, y0);
                hi = Math.max(hi, y0);
            }
        });

        if (!isFinite(lo) || !isFinite(hi)) return null;
        var span = hi - lo || Math.abs(hi) || 1;
        return [lo - span * PAD, hi + span * PAD];
    }

    function rescale(gd) {
        if (!wantsAutoscale(gd)) return;
        var range = visibleYRange(gd);
        if (!range) return;
        var current = gd._fullLayout.yaxis.range;
        if (current && Math.abs(current[0] - range[0]) < 1e-9 && Math.abs(current[1] - range[1]) < 1e-9) return;
        window.Plotly.relayout(gd, { "yaxis.range": range, "yaxis.autorange": false });
    }

    function touchesX(update) {
        return Object.keys(update || {}).some(function (k) { return k.indexOf("xaxis.") === 0; });
    }

    function attach(gd) {
        if (gd._autoscaleYAttached || typeof gd.on !== "function") return;
        gd._autoscaleYAttached = true;
        gd.on("plotly_relayout", function (update) {
            if (touchesX(update)) rescale(gd);
        });
        // Hiding/showing a country in the legend changes which points count
        gd.on("plotly_restyle", function () { rescale(gd); });
    }

    // Dash creates and replaces graphs dynamically (page changes, callbacks),
    // so look for new plot divs whenever the DOM changes.
    var pending = false;
    function scan() {
        pending = false;
        document.querySelectorAll(".js-plotly-plot").forEach(attach);
    }
    new MutationObserver(function () {
        if (!pending) {
            pending = true;
            window.requestAnimationFrame(scan);
        }
    }).observe(document.documentElement, { childList: true, subtree: true });
})();
