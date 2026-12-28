# Lcv — Live candle grid

**Hash:** `Lcv`  
**Type:** component  
**Source:** `js/forge-live-candles.js`, `js/forge-live-candles-worker.js`

## Purpose

Render many synchronized **5-minute** OHLC slots from a **5-second** slice stream on **one canvas** and **one worker**. Cap visible history at **26** bars (`2 × L13` lifecycle window).

## Visual contract

| Element | Expected look |
|---------|----------------|
| Slot frame | Dark `#0f172a` cell, `#1e293b` border, ticker label top-left 10px |
| Bull body | `#22c55e` filled rectangle between open and close |
| Bear body | `#ef4444` filled rectangle between open and close |
| Wick | `#94a3b8` vertical line low→high |
| Forming candle | Body/wick accent `#f59e0b` on the open 5m bucket |
| Density | Exactly **26** candles max per series; older bars dropped |

## Data

Worker ingests `{ t, o, h, l, c, v }` with `t` as Unix seconds (UTC). Aggregation floors to 5-minute buckets.

## Markers

Root canvas: `hash="Lcv"` and `data-ks-hash="Lcv"`, `data-ks-type="live-candle-grid"`.
