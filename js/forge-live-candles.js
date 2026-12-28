/**
 * Forge live candles — one canvas, one worker, many 5m slots (L13 × 2 cap).
 * See forge-data-charts.md § Live candle grid.
 */
(function (global) {
  'use strict';

  var VISIBLE_5M_DEFAULT = 26;
  var BULL = '#22c55e';
  var BEAR = '#ef4444';
  var WICK = '#94a3b8';
  var FORMING = '#f59e0b';
  var BG = '#0f172a';
  var GRID = '#1e293b';

  function defaultWorkerUrl() {
    var scripts = document.getElementsByTagName('script');
    for (var i = 0; i < scripts.length; i++) {
      var src = scripts[i].src || '';
      if (src.indexOf('forge-live-candles.js') >= 0) {
        return src.replace('forge-live-candles.js', 'forge-live-candles-worker.js');
      }
    }
    return '/vendor/ks-charts/js/forge-live-candles-worker.js';
  }

  function layoutGrid(count, width, height, pad) {
    var cols = Math.max(1, Math.ceil(Math.sqrt(count)));
    var rows = Math.ceil(count / cols);
    var cellW = (width - pad * 2) / cols;
    var cellH = (height - pad * 2) / rows;
    var slots = [];
    for (var i = 0; i < count; i++) {
      var col = i % cols;
      var row = Math.floor(i / cols);
      slots.push({
        id: String(i),
        x: pad + col * cellW,
        y: pad + row * cellH,
        w: cellW - 4,
        h: cellH - 4,
      });
    }
    return { cols, rows, slots };
  }

  function drawSlot(ctx, slot, bars, label) {
    var x = slot.x;
    var y = slot.y;
    var w = slot.w;
    var h = slot.h;
    ctx.fillStyle = BG;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = GRID;
    ctx.strokeRect(x, y, w, h);
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '10px system-ui,sans-serif';
    ctx.fillText(label || '', x + 4, y + 12);
    if (!bars || !bars.length) return;
    var lo = Infinity;
    var hi = -Infinity;
    bars.forEach(function (b) {
      lo = Math.min(lo, b[2]);
      hi = Math.max(hi, b[1]);
    });
    if (!isFinite(lo) || !isFinite(hi) || hi <= lo) return;
    var padY = 14;
    var chartTop = y + padY;
    var chartH = h - padY - 4;
    var n = bars.length;
    var slotW = w / Math.max(n, 1);
    var scale = chartH / (hi - lo);
    bars.forEach(function (b, idx) {
      var o = b[0];
      var bh = b[1];
      var bl = b[2];
      var c = b[3];
      var forming = b[4] === 1;
      var cx = x + idx * slotW + slotW * 0.5;
      var bodyTop = chartTop + (hi - Math.max(o, c)) * scale;
      var bodyBot = chartTop + (hi - Math.min(o, c)) * scale;
      var wickTop = chartTop + (hi - bh) * scale;
      var wickBot = chartTop + (hi - bl) * scale;
      ctx.strokeStyle = forming ? FORMING : WICK;
      ctx.beginPath();
      ctx.moveTo(cx, wickTop);
      ctx.lineTo(cx, wickBot);
      ctx.stroke();
      var up = c >= o;
      ctx.fillStyle = forming ? FORMING : up ? BULL : BEAR;
      var bw = Math.max(2, slotW * 0.55);
      ctx.fillRect(cx - bw / 2, bodyTop, bw, Math.max(1, bodyBot - bodyTop));
    });
  }

  function mount(container, options) {
    if (!container) throw new Error('ForgeLiveCandles: container required');
    var opts = options || {};
    var visibleBars = opts.visibleBars || VISIBLE_5M_DEFAULT;
    var workerUrl = opts.workerUrl || defaultWorkerUrl();
    var labels = opts.labels || [];
    var seriesIds = opts.seriesIds || labels.map(function (_, i) {
      return String(i);
    });

    var canvas = document.createElement('canvas');
    canvas.setAttribute('data-ks-type', 'live-candle-grid');
    canvas.setAttribute('data-ks-name', 'ForgeLiveCandles');
    if (opts.hash) {
      canvas.setAttribute('hash', opts.hash);
      canvas.setAttribute('data-ks-hash', opts.hash);
    }
    canvas.style.width = '100%';
    canvas.style.height = (opts.height || 480) + 'px';
    canvas.style.display = 'block';
    container.innerHTML = '';
    container.appendChild(canvas);

    var worker = new Worker(workerUrl);
    var slots = [];
    var slotBySeries = {};
    var raf = 0;
    var destroyed = false;
    var frameMs = 0;
    var lastFrameAt = 0;

    function resize() {
      var rect = canvas.getBoundingClientRect();
      var dpr = global.devicePixelRatio || 1;
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      var layout = layoutGrid(seriesIds.length, canvas.width, canvas.height, 8 * dpr);
      slots = layout.slots.map(function (s, i) {
        var sid = seriesIds[i] || String(i);
        slotBySeries[sid] = s;
        return Object.assign({ seriesId: sid, label: labels[i] || sid }, s);
      });
    }

    function paintFrame(seriesData) {
      var ctx = canvas.getContext('2d');
      if (!ctx) return;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      slots.forEach(function (slot) {
        var bars = seriesData[slot.seriesId] || [];
        drawSlot(ctx, slot, bars, slot.label);
      });
      var now = performance.now();
      if (lastFrameAt) frameMs = now - lastFrameAt;
      lastFrameAt = now;
    }

    function requestPaint() {
      if (destroyed) return;
      worker.postMessage({ type: 'snapshot' });
    }

    worker.onmessage = function (ev) {
      var msg = ev.data || {};
      if (msg.type === 'frame') {
        paintFrame(msg.series || {});
      }
    };

    worker.postMessage({ type: 'config', visibleBars: visibleBars, seriesIds: seriesIds });

    var ro = typeof ResizeObserver !== 'undefined'
      ? new ResizeObserver(function () {
          resize();
          requestPaint();
        })
      : null;
    resize();
    if (ro) ro.observe(canvas);
    else global.addEventListener('resize', function () {
      resize();
      requestPaint();
    });

    function loop() {
      if (destroyed) return;
      requestPaint();
      raf = global.requestAnimationFrame(loop);
    }
    if (opts.animate !== false) loop();

    function ingest(seriesId, slice) {
      worker.postMessage({
        type: 'ingest',
        seriesId: seriesId,
        t: slice.t,
        o: slice.o,
        h: slice.h,
        l: slice.l,
        c: slice.c,
        v: slice.v || 0,
      });
    }

    function setClosedBars(seriesId, rows) {
      worker.postMessage({ type: 'setClosed', seriesId: seriesId, bars: rows });
    }

    function patchForming(seriesId, c, h, l) {
      worker.postMessage({ type: 'patchForming', seriesId: seriesId, c: c, h: h, l: l });
    }

    function playTape(tapeSlices, seriesId, playOpts) {
      var cfg = playOpts || {};
      var speed = cfg.speed == null ? 1 : cfg.speed;
      var lagMs = cfg.lagMs == null ? 1100 : cfg.lagMs;
      var slices = tapeSlices || [];
      if (!slices.length) return function () {};
      var t0 = slices[0].t * 1000;
      var wall0 = performance.now();
      var idx = 0;
      var timer = 0;
      function tick() {
        if (destroyed) return;
        var elapsed = (performance.now() - wall0) * speed;
        while (idx < slices.length && slices[idx].t * 1000 - t0 + lagMs <= elapsed) {
          var sl = slices[idx];
          ingest(seriesId, sl);
          idx += 1;
        }
        if (idx < slices.length) {
          timer = global.setTimeout(tick, 16);
        } else if (cfg.loop) {
          idx = 0;
          wall0 = performance.now();
          timer = global.setTimeout(tick, 16);
        }
      }
      tick();
      return function stop() {
        if (timer) global.clearTimeout(timer);
      };
    }

    function destroy() {
      destroyed = true;
      if (raf) global.cancelAnimationFrame(raf);
      if (ro) ro.disconnect();
      worker.terminate();
    }

    return {
      canvas: canvas,
      ingest: ingest,
      setClosedBars: setClosedBars,
      patchForming: patchForming,
      playTape: playTape,
      requestPaint: requestPaint,
      getFrameMs: function () {
        return frameMs;
      },
      destroy: destroy,
      worker: worker,
    };
  }

  global.ForgeLiveCandles = {
    mount: mount,
    VISIBLE_5M_DEFAULT: VISIBLE_5M_DEFAULT,
  };
})(typeof window !== 'undefined' ? window : self);
