/* eslint-disable no-restricted-globals */
'use strict';

const BUCKET_SEC = 300;

function floorBucket(tsSec) {
  return Math.floor(tsSec / BUCKET_SEC) * BUCKET_SEC;
}

class SeriesRing {
  constructor(visibleBars) {
    this.visibleBars = visibleBars;
    this.bars = [];
  }

  ingest(tSec, o, h, l, c, v) {
    const start = floorBucket(tSec);
    let cur = this.bars.length ? this.bars[this.bars.length - 1] : null;
    if (!cur || cur.start !== start) {
      if (cur) cur.forming = false;
      if (this.bars.length >= this.visibleBars) {
        this.bars.shift();
      }
      cur = { start, o, h, l, c, v: v || 0, forming: true };
      this.bars.push(cur);
      return;
    }
    cur.h = Math.max(cur.h, h);
    cur.l = Math.min(cur.l, l);
    cur.c = c;
    cur.v += v || 0;
  }

  setClosedBars(rows) {
    this.bars = rows.slice(-this.visibleBars).map((r) => ({
      start: r.start,
      o: r.o,
      h: r.h,
      l: r.l,
      c: r.c,
      v: r.v || 0,
      forming: false,
    }));
  }

  patchForming(close, high, low) {
    if (!this.bars.length) return;
    const cur = this.bars[this.bars.length - 1];
    if (!cur.forming) return;
    cur.c = close;
    if (high != null) cur.h = Math.max(cur.h, high);
    if (low != null) cur.l = Math.min(cur.l, low);
  }

  snapshot() {
    return this.bars.map((b) => [b.o, b.h, b.l, b.c, b.forming ? 1 : 0]);
  }
}

const series = new Map();
let visibleBars = 26;

self.onmessage = (ev) => {
  const msg = ev.data || {};
  if (msg.type === 'config') {
    visibleBars = msg.visibleBars || 26;
    series.clear();
    const ids = msg.seriesIds || [];
    ids.forEach((id) => series.set(id, new SeriesRing(visibleBars)));
    self.postMessage({ type: 'ready' });
    return;
  }
  if (msg.type === 'ensure') {
    (msg.seriesIds || []).forEach((id) => {
      if (!series.has(id)) series.set(id, new SeriesRing(visibleBars));
    });
    return;
  }
  if (msg.type === 'ingest') {
    let ring = series.get(msg.seriesId);
    if (!ring) {
      ring = new SeriesRing(visibleBars);
      series.set(msg.seriesId, ring);
    }
    ring.ingest(msg.t, msg.o, msg.h, msg.l, msg.c, msg.v);
    return;
  }
  if (msg.type === 'setClosed') {
    let ring = series.get(msg.seriesId);
    if (!ring) {
      ring = new SeriesRing(visibleBars);
      series.set(msg.seriesId, ring);
    }
    ring.setClosedBars(msg.bars || []);
    return;
  }
  if (msg.type === 'patchForming') {
    const ring = series.get(msg.seriesId);
    if (ring) ring.patchForming(msg.c, msg.h, msg.l);
    return;
  }
  if (msg.type === 'snapshot') {
    const out = {};
    series.forEach((ring, id) => {
      out[id] = ring.snapshot();
    });
    self.postMessage({ type: 'frame', series: out });
    return;
  }
  if (msg.type === 'reset') {
    series.clear();
    self.postMessage({ type: 'ready' });
  }
};
