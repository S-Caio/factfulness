/*
 * "Log x axis" / "Log y axis" checkboxes under every cross-country scatter plot.
 *
 * plotting.wb_scatter puts layout.meta.log_axes on its figures: per axis, the linear
 * values and their log form (a plain log axis, or symmetric-log values with real-unit
 * tick labels when the axis has zero/negative values). This script shows the checkboxes
 * while such a figure is on screen and switches axes in the browser, without a server
 * round trip. Dash loads every .js file in assets/ automatically.
 */
(function () {
    "use strict";

    function logAxes(gd) {
        var meta = gd.layout && gd.layout.meta;
        return meta && meta.log_axes ? meta.log_axes : null;
    }

    function axisTitle(spec, on) {
        if (!spec.base) return "";
        return on ? spec.base + " (" + spec.label + ")" : spec.base;
    }

    function setLog(gd, axis, on) {
        var spec = logAxes(gd)[axis];
        var key = axis + "axis.";
        var data = {}, layout = {};
        layout[key + "title.text"] = axisTitle(spec, on);
        if (spec.range_linear) {
            // Animated figure (Lab year slider): fixed ranges, so the axis doesn't jump between years
            layout[key + "range"] = on ? spec.range_log : spec.range_linear;
            layout[key + "autorange"] = false;
        } else {
            layout[key + "autorange"] = true;
        }
        if (spec.mode === "log") {
            layout[key + "type"] = on ? "log" : "linear";
        } else {
            data[axis] = on ? spec.values : spec.linear;
            layout[key + "type"] = "linear";
            layout[key + "tickvals"] = on ? spec.tickvals : null;
            layout[key + "ticktext"] = on ? spec.ticktext : null;
        }
        spec.on = on;
        var traces = spec.linear.map(function (_, i) { return i; });
        window.Plotly.update(gd, data, layout, traces);
    }

    function checkbox(gd, axis, spec) {
        var label = document.createElement("label");
        label.className = "fx-log-option";
        var input = document.createElement("input");
        input.type = "checkbox";
        input.checked = !!spec.on;
        input.addEventListener("change", function () { setLog(gd, axis, input.checked); });
        label.appendChild(input);
        label.appendChild(document.createTextNode(" Log " + axis + " axis"));
        return label;
    }

    function removeBar(gd) {
        if (gd._logBar) gd._logBar.remove();
        gd._logBar = null;
        gd._logAxes = null;
    }

    // Build the checkboxes for the figure currently in gd (once per new figure from Dash)
    function sync(gd) {
        var axes = logAxes(gd);
        if (!axes) { removeBar(gd); return; }
        if (gd._logAxes === axes && gd._logBar && gd._logBar.isConnected) return;  // our own update, or a resize
        removeBar(gd);
        gd._logAxes = axes;
        var bar = document.createElement("div");
        bar.className = "fx-log-toggle";
        bar.style.cssText = "display:flex;justify-content:center;gap:1.25rem;flex-wrap:wrap;margin:0.25rem 0 0.5rem;";
        ["x", "y"].forEach(function (axis) {
            if (axes[axis] && axes[axis].mode !== "none") bar.appendChild(checkbox(gd, axis, axes[axis]));
        });
        var root = gd.closest(".dash-graph") || gd.parentElement;
        root.after(bar);
        gd._logBar = bar;
    }

    function attach(gd) {
        if (gd._scatterLogAttached || typeof gd.on !== "function") return;
        gd._scatterLogAttached = true;
        gd.on("plotly_afterplot", function () { sync(gd); });
        sync(gd);
    }

    // Dash creates and replaces graphs dynamically, so look for plots whenever the DOM changes
    var pending = false;
    function scan() {
        pending = false;
        document.querySelectorAll(".js-plotly-plot").forEach(attach);
        document.querySelectorAll(".fx-log-toggle").forEach(function (bar) {
            var prev = bar.previousElementSibling;
            if (!prev || !prev.querySelector(".js-plotly-plot")) bar.remove();  // its graph is gone
        });
    }
    new MutationObserver(function () {
        if (!pending) {
            pending = true;
            window.requestAnimationFrame(scan);
        }
    }).observe(document.documentElement, { childList: true, subtree: true });
})();
