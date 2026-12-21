/** Pure layout and stroke rules for ForgeWeightedGraph. */

export type WeightedGraphNode = {
  id: string
  label: string
  group?: string
  x?: number
  y?: number
}

export type WeightedGraphEdge = {
  id?: string
  from: string
  to: string
  weight?: number | null
  label?: string
  kind?: string
}

export type PlacedGraphNode = WeightedGraphNode & { x: number; y: number }

const COLUMN_WIDTH = 210
const ROW_HEIGHT = 58
const PADDING = 36

export function strokeWidthForWeight(
  weight: number | null | undefined,
  min: number,
  max: number,
): number {
  if (typeof weight !== 'number' || !Number.isFinite(weight)) return 1.25
  if (!(max > min)) return 3
  const t = (weight - min) / (max - min)
  return 1.25 + Math.min(1, Math.max(0, t)) * 3.75
}

export function weightExtent(edges: WeightedGraphEdge[]): { min: number; max: number } {
  const values = edges
    .map((edge) => edge.weight)
    .filter((weight): weight is number => typeof weight === 'number' && Number.isFinite(weight))
  if (!values.length) return { min: 0, max: 0 }
  return { min: Math.min(...values), max: Math.max(...values) }
}

export function edgeIsDashed(kind?: string): boolean {
  return kind === 'demand_signal' || kind === 'lineage'
}

export function layoutWeightedNodes(nodes: WeightedGraphNode[]): PlacedGraphNode[] {
  const positioned = nodes.every((node) => Number.isFinite(node.x) && Number.isFinite(node.y))
  if (nodes.length && positioned) {
    return nodes.map((node) => ({ ...node, x: node.x as number, y: node.y as number }))
  }
  const order: string[] = []
  const buckets = new Map<string, WeightedGraphNode[]>()
  for (const node of nodes) {
    const key = node.group || 'ungrouped'
    if (!buckets.has(key)) {
      order.push(key)
      buckets.set(key, [])
    }
    buckets.get(key)!.push(node)
  }
  const placed: PlacedGraphNode[] = []
  order.forEach((key, column) => {
    buckets.get(key)!.forEach((node, row) => {
      placed.push({
        ...node,
        x: PADDING + column * COLUMN_WIDTH,
        y: PADDING + row * ROW_HEIGHT,
      })
    })
  })
  return placed
}

export function edgesTouching(edges: WeightedGraphEdge[], nodeId: string): WeightedGraphEdge[] {
  return edges.filter((edge) => edge.from === nodeId || edge.to === nodeId)
}

export function neighborhoodNodeIds(edges: WeightedGraphEdge[], nodeId: string): Set<string> {
  const ids = new Set<string>([nodeId])
  for (const edge of edgesTouching(edges, nodeId)) {
    ids.add(edge.from)
    ids.add(edge.to)
  }
  return ids
}

export function frameGraph(
  bounds: { x: number; y: number; width: number; height: number },
  points: { x: number; y: number }[],
  minScale: number,
  maxScale: number,
): { scale: number; pan: { x: number; y: number } } {
  if (!points.length || bounds.width <= 0 || bounds.height <= 0) {
    return { scale: 1, pan: { x: 0, y: 0 } }
  }
  const pad = 48
  const minX = Math.min(...points.map((point) => point.x)) - pad
  const maxX = Math.max(...points.map((point) => point.x)) + pad
  const minY = Math.min(...points.map((point) => point.y)) - pad
  const maxY = Math.max(...points.map((point) => point.y)) + pad
  const width = Math.max(80, maxX - minX)
  const height = Math.max(80, maxY - minY)
  const fitted = Math.min(bounds.width / width, bounds.height / height)
  const scale = Math.min(maxScale, Math.max(minScale, fitted))
  const centerX = (minX + maxX) / 2
  const centerY = (minY + maxY) / 2
  return {
    scale,
    pan: {
      x: bounds.x + bounds.width / 2 - centerX * scale,
      y: bounds.y + bounds.height / 2 - centerY * scale,
    },
  }
}
