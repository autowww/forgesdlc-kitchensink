/**
 * Zoomable directed graph. Stroke width follows a numeric weight when one is present.
 * A missing weight stays thin and is not treated as zero importance.
 */
import { useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react'
import { ksReactPrimitiveAttrs } from './ksVisualAttrs'
import {
  edgeIsDashed,
  frameGraph,
  layoutWeightedNodes,
  strokeWidthForWeight,
  weightExtent,
  type WeightedGraphEdge,
  type WeightedGraphNode,
} from './weightedGraphModel'

export type { WeightedGraphEdge, WeightedGraphNode } from './weightedGraphModel'
export { edgesTouching, frameGraph, layoutWeightedNodes, neighborhoodNodeIds, strokeWidthForWeight } from './weightedGraphModel'

export type ForgeWeightedGraphProps = {
  nodes: WeightedGraphNode[]
  edges: WeightedGraphEdge[]
  selectedNodeId?: string | null
  selectedEdgeId?: string | null
  onSelectNode?: (id: string | null) => void
  onSelectEdge?: (id: string | null) => void
  className?: string
  ariaLabel?: string
}

const ZOOM_MIN = 0.35
const ZOOM_MAX = 3
const ZOOM_STEP = 1.15

function edgeKey(edge: WeightedGraphEdge, index: number): string {
  return edge.id || `${edge.from}-${edge.to}-${edge.kind || ''}-${index}`
}

export function ForgeWeightedGraph({
  nodes,
  edges,
  selectedNodeId,
  selectedEdgeId,
  onSelectNode,
  onSelectEdge,
  className,
  ariaLabel = 'Weighted graph',
}: ForgeWeightedGraphProps) {
  const placed = useMemo(() => layoutWeightedNodes(nodes), [nodes])
  const extent = useMemo(() => weightExtent(edges), [edges])
  const byId = useMemo(() => new Map(placed.map((node) => [node.id, node])), [placed])
  const [scale, setScale] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const drag = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null)
  const svgRef = useRef<SVGSVGElement | null>(null)
  const viewportRef = useRef<HTMLDivElement | null>(null)

  const bounds = useMemo(() => {
    if (!placed.length) return { x: 0, y: 0, width: 640, height: 360 }
    const xs = placed.map((node) => node.x)
    const ys = placed.map((node) => node.y)
    const minX = Math.min(...xs) - 80
    const minY = Math.min(...ys) - 40
    const maxX = Math.max(...xs) + 160
    const maxY = Math.max(...ys) + 48
    return { x: minX, y: minY, width: Math.max(320, maxX - minX), height: Math.max(240, maxY - minY) }
  }, [placed])

  function zoomBy(factor: number) {
    setScale((current) => Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, current * factor)))
  }

  function fit() {
    setScale(1)
    setPan({ x: 0, y: 0 })
  }

  function onPointerDown(event: ReactPointerEvent<SVGSVGElement>) {
    if (event.target !== event.currentTarget && !(event.target as Element).classList?.contains('ks-weighted-graph__canvas')) {
      return
    }
    drag.current = { x: event.clientX, y: event.clientY, panX: pan.x, panY: pan.y }
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  function onPointerMove(event: ReactPointerEvent<SVGSVGElement>) {
    if (!drag.current) return
    setPan({
      x: drag.current.panX + (event.clientX - drag.current.x),
      y: drag.current.panY + (event.clientY - drag.current.y),
    })
  }

  function onPointerUp() {
    drag.current = null
  }

  function clearSelection() {
    onSelectNode?.(null)
    onSelectEdge?.(null)
  }

  useEffect(() => {
    const node = viewportRef.current
    if (!node) return
    const onWheel = (event: WheelEvent) => {
      event.preventDefault()
      zoomBy(event.deltaY > 0 ? 1 / ZOOM_STEP : ZOOM_STEP)
    }
    node.addEventListener('wheel', onWheel, { passive: false })
    return () => node.removeEventListener('wheel', onWheel)
  }, [])

  useEffect(() => {
    if (!selectedNodeId) return
    const points = placed.filter((node) => {
      if (node.id === selectedNodeId) return true
      return edges.some(
        (edge) =>
          (edge.from === selectedNodeId && edge.to === node.id) ||
          (edge.to === selectedNodeId && edge.from === node.id),
      )
    })
    const next = frameGraph(bounds, points, ZOOM_MIN, ZOOM_MAX)
    setScale(next.scale)
    setPan(next.pan)
  }, [selectedNodeId])

  useEffect(() => {
    const svg = svgRef.current
    if (!svg) return
    const onClick = (event: MouseEvent) => {
      const target = event.target as Element | null
      const node = target?.closest?.(".ks-weighted-graph__node")
      if (node) {
        onSelectNode?.(node.getAttribute("data-node-id"))
        onSelectEdge?.(null)
        return
      }
      const edge = target?.closest?.(".ks-weighted-graph__edge")
      if (edge) {
        onSelectEdge?.(edge.getAttribute("data-edge-id"))
        onSelectNode?.(null)
        return
      }
      if (target === svg) clearSelection()
    }
    svg.addEventListener("click", onClick, true)
    return () => svg.removeEventListener("click", onClick, true)
  })

  const selectedEdge = edges.find((edge, index) => edgeKey(edge, index) === selectedEdgeId)
  const selectedNode = placed.find((node) => node.id === selectedNodeId)

  return (
    <div
      {...ksReactPrimitiveAttrs('ForgeWeightedGraph')}
      className={`ks-weighted-graph${className ? ` ${className}` : ''}`}
    >
      <div className="ks-weighted-graph__toolbar" role="toolbar" aria-label="Graph zoom">
        <button type="button" onClick={() => zoomBy(ZOOM_STEP)}>
          Zoom in
        </button>
        <button type="button" onClick={() => zoomBy(1 / ZOOM_STEP)}>
          Zoom out
        </button>
        <button type="button" onClick={fit}>
          Fit
        </button>
        <span className="ks-weighted-graph__zoom">{Math.round(scale * 100)}%</span>
      </div>
      <div className="ks-weighted-graph__viewport" ref={viewportRef}>
        <svg
          ref={svgRef}
          className="ks-weighted-graph__canvas"
          viewBox={`${bounds.x} ${bounds.y} ${bounds.width} ${bounds.height}`}
          role="img"
          aria-label={ariaLabel}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onClick={(event) => {
            if (event.target === event.currentTarget) clearSelection()
          }}
        >
          <g transform={`translate(${pan.x} ${pan.y}) scale(${scale})`}>
            {edges.map((edge, index) => {
              const from = byId.get(edge.from)
              const to = byId.get(edge.to)
              if (!from || !to) return null
              const key = edgeKey(edge, index)
              const touches =
                !selectedNodeId || edge.from === selectedNodeId || edge.to === selectedNodeId
              const active = selectedEdgeId === key
              return (
                <line
                  key={key}
                  x1={from.x}
                  y1={from.y}
                  x2={to.x}
                  y2={to.y}
                  data-edge-id={key}
                  className={`ks-weighted-graph__edge${active ? ' ks-weighted-graph__edge--active' : ''}${
                    touches ? '' : ' ks-weighted-graph__edge--dim'
                  }`}
                  strokeWidth={strokeWidthForWeight(edge.weight, extent.min, extent.max)}
                  strokeDasharray={edgeIsDashed(edge.kind) ? '5 4' : undefined}
                  onClick={(event) => {
                    event.stopPropagation()
                    onSelectEdge?.(key)
                    onSelectNode?.(null)
                  }}
                >
                  <title>
                    {edge.from} → {edge.to}
                    {edge.label ? ` · ${edge.label}` : ''}
                    {edge.weight != null ? ` · weight ${edge.weight}` : ''}
                  </title>
                </line>
              )
            })}
            {placed.map((node) => {
              const active = node.id === selectedNodeId
              const dim = Boolean(selectedNodeId) && !active && !edges.some(
                (edge) =>
                  (edge.from === selectedNodeId && edge.to === node.id) ||
                  (edge.to === selectedNodeId && edge.from === node.id),
              )
              return (
                <g
                  key={node.id}
                  data-node-id={node.id}
                  className={`ks-weighted-graph__node${active ? ' ks-weighted-graph__node--active' : ''}${
                    dim ? ' ks-weighted-graph__node--dim' : ''
                  }`}
                  transform={`translate(${node.x} ${node.y})`}
                  onClick={(event) => {
                    event.stopPropagation()
                    onSelectNode?.(node.id)
                    onSelectEdge?.(null)
                  }}
                >
                  <rect x={-18} y={-18} width={108} height={36} fill="transparent" />
                  <circle r={14} />
                  <text x={20} y={4}>
                    {node.label}
                  </text>
                </g>
              )
            })}
          </g>
        </svg>
      </div>
      <p className="ks-weighted-graph__detail">
        {selectedEdge
          ? `${selectedEdge.from} → ${selectedEdge.to}${selectedEdge.label ? ` · ${selectedEdge.label}` : ''}${
              selectedEdge.kind ? ` · ${selectedEdge.kind}` : ''
            }${selectedEdge.weight != null ? ` · weight ${selectedEdge.weight}` : ''}`
          : selectedNode
            ? selectedNode.label
            : 'Select a node or link.'}
      </p>
    </div>
  )
}
