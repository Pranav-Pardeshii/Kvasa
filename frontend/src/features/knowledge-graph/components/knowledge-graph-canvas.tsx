import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  GitMerge,
  Network,
  RotateCcw,
  Sparkles,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import type { DomainType } from "../../sources/api/sources-api";
import { getKnowledgeGraph } from "../api/graph-api";
import type { ConceptEdgeResponse, ConceptNodeStatus } from "../types/graph-types";

interface KnowledgeGraphCanvasProps {
  initialStatusFilter?: ConceptNodeStatus | "all";
  onStatusFilterChange?: (status: ConceptNodeStatus | "all") => void;
  onStartTeachingSource?: (sourceId: string) => void;
  onNavigateCurated?: () => void;
}

interface NodePosition {
  x: number;
  y: number;
}

const DOMAIN_COLORS: Record<string, string> = {
  tech: "var(--oil-prussian)",
  science: "var(--oil-viridian)",
  psychology: "var(--oil-ochre)",
  economics: "var(--oil-umber)",
  philosophy: "var(--oil-sienna)",
};

const STATUS_BORDER_COLORS: Record<ConceptNodeStatus, string> = {
  synthesized: "var(--oil-viridian)",
  grounded: "var(--oil-viridian)",
  forming: "var(--oil-ochre)",
  misaligned: "var(--oil-sienna)",
};

const STATUS_LABELS: Record<ConceptNodeStatus, string> = {
  synthesized: "Synthesized",
  grounded: "Grounded",
  forming: "Forming",
  misaligned: "Misaligned",
};

function wrapNodeLabel(text: string, maxCharsPerLine = 20, maxLines = 2): string[] {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return [text];

  const lines: string[] = [];
  let current = "";

  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (candidate.length <= maxCharsPerLine) {
      current = candidate;
    } else if (current) {
      lines.push(current);
      if (lines.length === maxLines) {
        const last = lines[maxLines - 1];
        lines[maxLines - 1] =
          last.length >= maxCharsPerLine ? `${last.slice(0, maxCharsPerLine - 1)}…` : `${last}…`;
        return lines;
      }
      current = word;
    } else {
      lines.push(`${word.slice(0, maxCharsPerLine - 1)}…`);
      if (lines.length === maxLines) return lines;
      current = "";
    }
  }

  if (current) {
    lines.push(
      current.length > maxCharsPerLine ? `${current.slice(0, maxCharsPerLine - 1)}…` : current,
    );
  }

  return lines.slice(0, maxLines);
}

function computeDeterministicLayout(
  nodes: Array<{ id: string }>,
  edges: Array<{ source_node_id: string; target_node_id: string }>,
  existing: Record<string, NodePosition>,
  centerX: number,
  centerY: number,
): Record<string, NodePosition> {
  const next: Record<string, NodePosition> = { ...existing };
  const unpositioned = nodes.filter((n) => !next[n.id]);
  if (unpositioned.length === 0) return next;

  if (nodes.length === 1 && !next[nodes[0].id]) {
    next[nodes[0].id] = { x: centerX, y: centerY };
    return next;
  }

  const GOLDEN_ANGLE = 2.399963229728653;
  const pinned = new Set<string>(Object.keys(existing));

  // Deterministic golden-angle spiral seed for unpositioned nodes
  unpositioned.forEach((node, idx) => {
    const step = idx + 1;
    const radius = 115 * Math.sqrt(step);
    const angle = step * GOLDEN_ANGLE;
    next[node.id] = {
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle),
    };
  });

  // Elliptical repulsion + gentle edge attraction to guarantee zero label overlap
  const MIN_DX = 175;
  const MIN_DY = 115;
  const IDEAL_EDGE_LEN = 220;
  const ITERATIONS = 90;

  for (let iter = 0; iter < ITERATIONS; iter++) {
    const forces: Record<string, { fx: number; fy: number }> = {};
    for (const node of nodes) {
      forces[node.id] = { fx: 0, fy: 0 };
    }

    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i];
        const b = nodes[j];
        const posA = next[a.id];
        const posB = next[b.id];
        let dx = posA.x - posB.x;
        let dy = posA.y - posB.y;

        if (dx === 0 && dy === 0) {
          const fallbackAngle = ((i * 7 + j * 13) % 360) * (Math.PI / 180);
          dx = Math.cos(fallbackAngle) * 0.5;
          dy = Math.sin(fallbackAngle) * 0.5;
        }

        const normDist = Math.hypot(dx / MIN_DX, dy / MIN_DY);
        if (normDist < 1) {
          const overlap = (1 - normDist) / Math.max(normDist, 0.05);
          const pushX = (dx / MIN_DX) * overlap * 36;
          const pushY = (dy / MIN_DY) * overlap * 36;
          forces[a.id].fx += pushX;
          forces[a.id].fy += pushY;
          forces[b.id].fx -= pushX;
          forces[b.id].fy -= pushY;
        }
      }
    }

    for (const edge of edges) {
      const posS = next[edge.source_node_id];
      const posT = next[edge.target_node_id];
      if (!posS || !posT) continue;
      const dx = posT.x - posS.x;
      const dy = posT.y - posS.y;
      const dist = Math.hypot(dx, dy) || 1;
      if (dist > IDEAL_EDGE_LEN) {
        const pull = (dist - IDEAL_EDGE_LEN) * 0.03;
        const px = (dx / dist) * pull;
        const py = (dy / dist) * pull;
        if (forces[edge.source_node_id]) {
          forces[edge.source_node_id].fx += px;
          forces[edge.source_node_id].fy += py;
        }
        if (forces[edge.target_node_id]) {
          forces[edge.target_node_id].fx -= px;
          forces[edge.target_node_id].fy -= py;
        }
      }
    }

    for (const node of nodes) {
      if (pinned.has(node.id)) continue;
      const pos = next[node.id];
      const f = forces[node.id];
      const gx = (centerX - pos.x) * 0.015;
      const gy = (centerY - pos.y) * 0.015;
      pos.x += Math.max(-24, Math.min(24, f.fx + gx));
      pos.y += Math.max(-24, Math.min(24, f.fy + gy));
    }
  }

  for (const node of unpositioned) {
    next[node.id] = {
      x: Math.round(next[node.id].x),
      y: Math.round(next[node.id].y),
    };
  }

  return next;
}

export function KnowledgeGraphCanvas({
  initialStatusFilter = "all",
  onStatusFilterChange,
  onStartTeachingSource,
  onNavigateCurated,
}: KnowledgeGraphCanvasProps) {
  const { session } = useAuth();
  const token = session?.access_token ?? "";

  const [statusFilter, setStatusFilter] = useState<ConceptNodeStatus | "all">(initialStatusFilter);
  const [domainFilter, setDomainFilter] = useState<DomainType | "all">("all");

  useEffect(() => {
    setStatusFilter(initialStatusFilter);
  }, [initialStatusFilter]);

  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);

  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const panStartRef = useRef({ x: 0, y: 0 });
  const panPointerStartRef = useRef({ mouseX: 0, mouseY: 0 });
  const didMoveRef = useRef(false);

  const [nodePositions, setNodePositions] = useState<Record<string, NodePosition>>({});
  const [draggedNodeId, setDraggedNodeId] = useState<string | null>(null);
  const dragStartRef = useRef({ mouseX: 0, mouseY: 0, nodeX: 0, nodeY: 0 });

  const containerRef = useRef<HTMLDivElement>(null);

  const graphQuery = useQuery({
    queryKey: ["knowledge_graph", statusFilter, domainFilter],
    queryFn: () =>
      getKnowledgeGraph(token, {
        status: statusFilter === "all" ? undefined : statusFilter,
        domain: domainFilter === "all" ? undefined : domainFilter,
      }),
    enabled: Boolean(token),
  });

  const graphData = graphQuery.data;
  const nodes = useMemo(() => graphData?.nodes ?? [], [graphData?.nodes]);
  const edges = useMemo(() => graphData?.edges ?? [], [graphData?.edges]);
  const stats = graphData?.stats ?? {
    total_nodes: 0,
    synthesized_count: 0,
    grounded_count: 0,
    forming_count: 0,
    misaligned_count: 0,
    total_edges: 0,
  };

  useEffect(() => {
    if (nodes.length === 0) return;

    setNodePositions((prev) => {
      const containerWidth = containerRef.current?.clientWidth || 0;
      const containerHeight = containerRef.current?.clientHeight || 0;
      const centerX = containerWidth > 0 ? Math.round(containerWidth / 2) : 450;
      const centerY = containerHeight > 0 ? Math.round(containerHeight / 2) : 320;
      return computeDeterministicLayout(nodes, edges, prev, centerX, centerY);
    });
  }, [nodes, edges]);

  useEffect(() => {
    if (!selectedNodeId && !selectedEdgeId) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setSelectedNodeId(null);
        setSelectedEdgeId(null);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [selectedNodeId, selectedEdgeId]);

  const nodeMap = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const selectedEdge = useMemo(
    () => edges.find((e) => e.id === selectedEdgeId) ?? null,
    [edges, selectedEdgeId],
  );

  const connectedEdgesForSelectedNode = useMemo(() => {
    if (!selectedNodeId) return [];
    return edges.filter(
      (e) => e.source_node_id === selectedNodeId || e.target_node_id === selectedNodeId,
    );
  }, [edges, selectedNodeId]);

  const handleCanvasPointerDown = (e: React.PointerEvent) => {
    if ((e.target as HTMLElement).tagName !== "svg" && (e.target as HTMLElement).id !== "canvas-bg")
      return;
    const clientX = typeof e.clientX === "number" && !isNaN(e.clientX) ? e.clientX : 0;
    const clientY = typeof e.clientY === "number" && !isNaN(e.clientY) ? e.clientY : 0;
    didMoveRef.current = false;
    setIsPanning(true);
    panStartRef.current = { x: clientX - pan.x, y: clientY - pan.y };
    panPointerStartRef.current = { mouseX: clientX, mouseY: clientY };
  };

  const handlePointerMove = useCallback(
    (e: React.PointerEvent) => {
      const clientX = typeof e.clientX === "number" && !isNaN(e.clientX) ? e.clientX : 0;
      const clientY = typeof e.clientY === "number" && !isNaN(e.clientY) ? e.clientY : 0;
      if (draggedNodeId) {
        const rawDx = clientX - dragStartRef.current.mouseX;
        const rawDy = clientY - dragStartRef.current.mouseY;
        if (Math.hypot(rawDx, rawDy) > 4) {
          didMoveRef.current = true;
        }
        const dx = rawDx / (zoom || 1);
        const dy = rawDy / (zoom || 1);
        if (!isNaN(dx) && !isNaN(dy)) {
          setNodePositions((prev) => ({
            ...prev,
            [draggedNodeId]: {
              x: Math.round(dragStartRef.current.nodeX + dx),
              y: Math.round(dragStartRef.current.nodeY + dy),
            },
          }));
        }
      } else if (isPanning) {
        const rawDx = clientX - panPointerStartRef.current.mouseX;
        const rawDy = clientY - panPointerStartRef.current.mouseY;
        if (Math.hypot(rawDx, rawDy) > 4) {
          didMoveRef.current = true;
        }
        setPan({
          x: Math.round(clientX - panStartRef.current.x),
          y: Math.round(clientY - panStartRef.current.y),
        });
      }
    },
    [draggedNodeId, isPanning, zoom],
  );

  const handlePointerUp = useCallback(() => {
    setDraggedNodeId(null);
    setIsPanning(false);
  }, []);

  const handleNodePointerDown = (e: React.PointerEvent, nodeId: string) => {
    e.stopPropagation();
    didMoveRef.current = false;
    setDraggedNodeId(nodeId);
    const clientX = typeof e.clientX === "number" && !isNaN(e.clientX) ? e.clientX : 0;
    const clientY = typeof e.clientY === "number" && !isNaN(e.clientY) ? e.clientY : 0;
    const pos = nodePositions[nodeId] ?? { x: 450, y: 320 };
    dragStartRef.current = {
      mouseX: clientX,
      mouseY: clientY,
      nodeX: pos.x,
      nodeY: pos.y,
    };
  };

  const handleEdgeClick = (e: React.MouseEvent, edge: ConceptEdgeResponse) => {
    e.stopPropagation();
    setSelectedEdgeId(edge.id);
  };

  const resetCamera = () => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const handleStatusChange = (nextStatus: ConceptNodeStatus | "all") => {
    setStatusFilter(nextStatus);
    onStatusFilterChange?.(nextStatus);
  };

  const totalGrounded = stats.grounded_count + stats.synthesized_count;
  const hasActiveFilters = statusFilter !== "all" || domainFilter !== "all";
  const isFilteredEmpty = stats.total_nodes > 0 || hasActiveFilters;

  const resetFilters = () => {
    handleStatusChange("all");
    setDomainFilter("all");
  };

  return (
    <div
      ref={containerRef}
      className="sketch-box relative w-full h-[calc(100vh-148px)] min-h-[500px] max-h-[680px] overflow-hidden select-none font-sans"
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
    >
      {/* 1. Responsive Top HUD: Filters & Real-Time Atlas Telemetry */}
      <div className="absolute top-4 left-4 right-4 z-20 flex flex-col lg:flex-row lg:items-start lg:justify-between gap-2 pointer-events-none">
        <div className="pointer-events-auto flex flex-wrap items-center gap-2">
          <div
            className="sketch-box flex flex-wrap items-center gap-1 p-1.5"
            role="radiogroup"
            aria-label="Status filter"
          >
            <button
              type="button"
              onClick={() => handleStatusChange("all")}
              className={`px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "all"
                  ? "bg-[var(--oil-primary)] text-[var(--oil-on-primary)]"
                  : "text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)]"
              }`}
            >
              All
            </button>
            <button
              type="button"
              onClick={() => handleStatusChange("synthesized")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors border ${
                statusFilter === "synthesized"
                  ? "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)] border-[var(--oil-viridian-border)]"
                  : "border-transparent text-[var(--ink-secondary)] hover:text-[var(--oil-viridian)] hover:bg-[var(--surface-hover)]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[var(--oil-viridian)]" />
              Synthesized
            </button>
            <button
              type="button"
              onClick={() => handleStatusChange("grounded")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors border ${
                statusFilter === "grounded"
                  ? "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)] border-[var(--oil-viridian-border)]"
                  : "border-transparent text-[var(--ink-secondary)] hover:text-[var(--oil-viridian)] hover:bg-[var(--surface-hover)]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[var(--oil-viridian)]" />
              Grounded
            </button>
            <button
              type="button"
              onClick={() => handleStatusChange("forming")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors border ${
                statusFilter === "forming"
                  ? "bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)] border-[var(--oil-ochre-border)]"
                  : "border-transparent text-[var(--ink-secondary)] hover:text-[var(--oil-ochre)] hover:bg-[var(--surface-hover)]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[var(--oil-ochre)]" />
              Forming
            </button>
            <button
              type="button"
              onClick={() => handleStatusChange("misaligned")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors border ${
                statusFilter === "misaligned"
                  ? "bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)] border-[var(--oil-sienna-border)]"
                  : "border-transparent text-[var(--ink-secondary)] hover:text-[var(--oil-sienna)] hover:bg-[var(--surface-hover)]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[var(--oil-sienna)]" />
              Misaligned
            </button>
          </div>

          <select
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value as DomainType | "all")}
            aria-label="Filter by Domain"
            className="sketch-box bg-[var(--surface-card)] text-xs text-[var(--ink-primary)] px-3 py-2 focus:outline-none focus:border-[var(--oil-primary)]"
          >
            <option value="all">All Domains</option>
            <option value="tech">tech</option>
            <option value="science">science</option>
            <option value="psychology">psychology</option>
            <option value="economics">economics</option>
            <option value="philosophy">philosophy</option>
          </select>
        </div>

        {/* Real-time Vault Telemetry HUD */}
        <div className="pointer-events-auto sketch-box-alt max-w-full flex flex-wrap items-center gap-x-2.5 gap-y-1 px-3 py-1.5 sm:px-3.5 sm:py-2 text-xs self-start lg:self-auto">
          <span className="text-[var(--oil-viridian)] font-medium flex items-center gap-1.5 whitespace-nowrap">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
            <span className="font-mono">{totalGrounded}</span> Grounded
          </span>
          <span className="text-[var(--oil-ochre)] font-medium flex items-center gap-1.5 whitespace-nowrap">
            <Clock className="w-3.5 h-3.5 shrink-0" />
            <span className="font-mono">{stats.forming_count}</span> Forming
          </span>
          {stats.misaligned_count > 0 && (
            <span className="text-[var(--oil-sienna)] font-medium flex items-center gap-1.5 whitespace-nowrap">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span className="font-mono">{stats.misaligned_count}</span> Misaligned
            </span>
          )}
          <span className="text-[var(--ink-primary)] font-medium flex items-center gap-1.5 whitespace-nowrap">
            <Network className="w-3.5 h-3.5 shrink-0 text-[var(--oil-primary)]" />
            <span className="font-mono">{stats.total_edges}</span> Synapses
          </span>
        </div>
      </div>

      {/* 2. Camera Controls */}
      <div className="absolute bottom-4 right-4 z-20 sketch-box flex items-center gap-1 p-1.5">
        <button
          type="button"
          onClick={() => setZoom((z) => Math.min(2.5, z + 0.15))}
          title="Zoom In"
          aria-label="Zoom In"
          className="p-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
        >
          <ZoomIn className="w-4 h-4" />
        </button>
        <button
          type="button"
          onClick={() => setZoom((z) => Math.max(0.4, z - 0.15))}
          title="Zoom Out"
          aria-label="Zoom Out"
          className="p-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
        >
          <ZoomOut className="w-4 h-4" />
        </button>
        <button
          type="button"
          onClick={resetCamera}
          title="Reset Camera"
          aria-label="Reset Camera"
          className="p-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
      </div>

      {/* Subtle Hand-Drawn Corner Compass Sketch (always anchored bottom-left) */}
      <svg
        width="64"
        height="72"
        viewBox="0 0 64 72"
        aria-hidden="true"
        className="absolute bottom-3 left-3 z-10 pointer-events-none select-none opacity-35"
      >
        <text
          x={32}
          y={15}
          textAnchor="middle"
          fill="var(--ink-line)"
          fontFamily="Caveat, cursive"
          fontSize={16}
          fontWeight="700"
        >
          N
        </text>
        <g transform="translate(32, 44)">
          <circle
            cx={0}
            cy={0}
            r={18}
            fill="none"
            stroke="var(--ink-line)"
            strokeWidth={1.2}
            strokeDasharray="3,3"
          />
          <path d="M 0 -22 L 0 22 M -22 0 L 22 0" stroke="var(--ink-line)" strokeWidth={1} />
        </g>
      </svg>

      {/* 3. Knowledge Atlas SVG Surface */}
      <div
        className="w-full h-full bg-atlas-paper cursor-grab active:cursor-grabbing"
        onPointerDown={handleCanvasPointerDown}
      >
        <svg
          id="canvas-bg"
          className="w-full h-full"
          style={{ width: "100%", height: "100%" }}
          onClick={() => {
            if (!didMoveRef.current) {
              setSelectedNodeId(null);
              setSelectedEdgeId(null);
            }
            didMoveRef.current = false;
          }}
        >
          <defs>
            <radialGradient id="dab-viridian" cx="35%" cy="35%" r="70%">
              <stop offset="0%" stopColor="var(--oil-viridian)" stopOpacity="0.82" />
              <stop offset="70%" stopColor="var(--oil-viridian)" stopOpacity="0.96" />
              <stop offset="100%" stopColor="var(--oil-viridian-hover)" stopOpacity="1" />
            </radialGradient>

            <radialGradient id="dab-prussian" cx="35%" cy="35%" r="70%">
              <stop offset="0%" stopColor="var(--oil-primary)" stopOpacity="0.82" />
              <stop offset="70%" stopColor="var(--oil-primary)" stopOpacity="0.96" />
              <stop offset="100%" stopColor="var(--oil-primary-hover)" stopOpacity="1" />
            </radialGradient>

            <radialGradient id="dab-ochre" cx="35%" cy="35%" r="70%">
              <stop offset="0%" stopColor="var(--oil-ochre)" stopOpacity="0.78" />
              <stop offset="100%" stopColor="var(--oil-ochre)" stopOpacity="1" />
            </radialGradient>

            <radialGradient id="dab-sienna" cx="35%" cy="35%" r="70%">
              <stop offset="0%" stopColor="var(--oil-sienna)" stopOpacity="0.8" />
              <stop offset="100%" stopColor="var(--oil-sienna)" stopOpacity="1" />
            </radialGradient>

            <marker
              id="edge-arrow"
              viewBox="0 0 10 10"
              refX="10"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--ink-line)" />
            </marker>
            <marker
              id="edge-arrow-active"
              viewBox="0 0 10 10"
              refX="10"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--oil-primary)" />
            </marker>
          </defs>

          <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
            {/* EDGES LAYER */}
            {edges.map((edge) => {
              const srcPos = nodePositions[edge.source_node_id];
              const tgtPos = nodePositions[edge.target_node_id];
              if (!srcPos || !tgtPos) return null;

              const srcNode = nodeMap.get(edge.source_node_id);
              const tgtNode = nodeMap.get(edge.target_node_id);
              const srcRingRadius = 20 + Math.min(10, (srcNode?.edge_count ?? 0) * 2) + 4;
              const tgtRingRadius = 20 + Math.min(10, (tgtNode?.edge_count ?? 0) * 2) + 4;
              const srcOuterOffset = srcRingRadius + 4;
              const tgtOuterOffset = tgtRingRadius + 4;

              const isEdgeSelected = edge.id === selectedEdgeId;
              const isConnectedToSelectedNode =
                selectedNodeId === edge.source_node_id || selectedNodeId === edge.target_node_id;

              const midX = (srcPos.x + tgtPos.x) / 2;
              const midY = (srcPos.y + tgtPos.y) / 2;
              const dx = tgtPos.x - srcPos.x;
              const dy = tgtPos.y - srcPos.y;
              const curveX = midX - dy * 0.15;
              const curveY = midY + dx * 0.15;

              const dxStart = curveX - srcPos.x;
              const dyStart = curveY - srcPos.y;
              const lenStart = Math.hypot(dxStart, dyStart);
              const startDist = lenStart > srcOuterOffset ? srcOuterOffset : lenStart * 0.4;
              const startX = lenStart > 0 ? srcPos.x + (dxStart / lenStart) * startDist : srcPos.x;
              const startY = lenStart > 0 ? srcPos.y + (dyStart / lenStart) * startDist : srcPos.y;

              const dxEnd = tgtPos.x - curveX;
              const dyEnd = tgtPos.y - curveY;
              const lenEnd = Math.hypot(dxEnd, dyEnd);
              const endDist = lenEnd > tgtOuterOffset ? tgtOuterOffset : lenEnd * 0.4;
              const endX = lenEnd > 0 ? tgtPos.x - (dxEnd / lenEnd) * endDist : tgtPos.x;
              const endY = lenEnd > 0 ? tgtPos.y - (dyEnd / lenEnd) * endDist : tgtPos.y;

              const pathD = `M ${startX} ${startY} Q ${curveX} ${curveY} ${endX} ${endY}`;

              const strokeColor =
                isEdgeSelected || isConnectedToSelectedNode
                  ? "var(--oil-primary)"
                  : "var(--ink-line)";
              const strokeWidth = isEdgeSelected ? 2.5 : isConnectedToSelectedNode ? 2.0 : 1.5;
              const markerId =
                isEdgeSelected || isConnectedToSelectedNode
                  ? "url(#edge-arrow-active)"
                  : "url(#edge-arrow)";

              return (
                <g key={edge.id} className="cursor-pointer">
                  <path
                    data-testid={`edge-hit-${edge.id}`}
                    aria-label={`edge ${edge.relation_type}`}
                    d={pathD}
                    fill="none"
                    stroke="transparent"
                    strokeWidth={16}
                    onClick={(e) => handleEdgeClick(e, edge)}
                  />
                  <path
                    d={pathD}
                    fill="none"
                    stroke={strokeColor}
                    strokeWidth={strokeWidth}
                    markerEnd={markerId}
                    strokeLinecap="round"
                    strokeDasharray={edge.relation_type === "contrasts_with" ? "4,4" : undefined}
                    onClick={(e) => handleEdgeClick(e, edge)}
                  />
                  {(isEdgeSelected || isConnectedToSelectedNode) && (
                    <text
                      x={curveX}
                      y={curveY}
                      fill="var(--ink-secondary)"
                      fontSize={14}
                      fontFamily="Caveat, cursive"
                      fontWeight="700"
                      textAnchor="middle"
                      className="pointer-events-none select-none"
                    >
                      {edge.relation_type}
                    </text>
                  )}
                </g>
              );
            })}

            {/* NODES LAYER */}
            {nodes.map((node) => {
              const pos = nodePositions[node.id] ?? { x: 450, y: 320 };
              const isSelected = node.id === selectedNodeId;
              const borderColor = STATUS_BORDER_COLORS[node.status] ?? "var(--oil-ochre)";
              const domainColor = DOMAIN_COLORS[node.domain] ?? "var(--oil-prussian)";

              const radius = 20 + Math.min(10, (node.edge_count ?? 0) * 2);
              const totalPillars = node.total_pillars ?? 0;
              const verifiedSet = new Set(node.verified_pillar_indices ?? []);
              const ringRadius = radius + 4;
              const circumference = 2 * Math.PI * ringRadius;
              const gap = totalPillars > 1 ? 4 : 0;
              const segmentLength =
                totalPillars > 0 ? Math.max(2, circumference / totalPillars - gap) : circumference;
              const isGroundedOrSynth = node.status === "grounded" || node.status === "synthesized";

              return (
                <g
                  key={node.id}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  className="cursor-pointer"
                  onPointerDown={(e) => handleNodePointerDown(e, node.id)}
                  onClick={(e) => {
                    e.stopPropagation();
                    if (!didMoveRef.current) {
                      setSelectedNodeId(node.id);
                      setSelectedEdgeId(null);
                    }
                    didMoveRef.current = false;
                  }}
                >
                  {/* Selected ink halo */}
                  {isSelected && (
                    <circle
                      r={ringRadius + 4}
                      fill="none"
                      stroke="var(--oil-primary)"
                      strokeWidth={1.5}
                      strokeDasharray="4,3"
                    />
                  )}

                  {/* Synthesized double dashed halo */}
                  {node.status === "synthesized" && (
                    <circle
                      r={ringRadius + 2}
                      fill="none"
                      stroke="var(--oil-viridian)"
                      strokeWidth={1.2}
                      strokeDasharray="4,3"
                      opacity={0.65}
                    />
                  )}

                  {/* Outer segmented pillar verification ring */}
                  {totalPillars > 0 ? (
                    <g data-testid={`segmented-ring-${node.id}`}>
                      {Array.from({ length: totalPillars }, (_, idx) => {
                        const isVerified = verifiedSet.has(idx);
                        const angle = -90 + (360 / totalPillars) * idx;
                        const segColor = isVerified
                          ? "var(--oil-viridian)"
                          : node.status === "misaligned"
                            ? "var(--oil-sienna)"
                            : "var(--border-hairline)";
                        return (
                          <circle
                            key={idx}
                            r={ringRadius}
                            fill="none"
                            stroke={segColor}
                            strokeWidth={isSelected ? 3.5 : 2.5}
                            strokeLinecap="round"
                            strokeDasharray={`${segmentLength} ${circumference - segmentLength}`}
                            transform={`rotate(${angle})`}
                          />
                        );
                      })}
                    </g>
                  ) : (
                    <circle
                      r={ringRadius}
                      fill="none"
                      stroke={borderColor}
                      strokeWidth={isSelected ? 3 : 1.5}
                    />
                  )}

                  {/* Painted Oil-Dab Node Core */}
                  {isGroundedOrSynth ? (
                    <circle
                      r={radius}
                      fill="url(#dab-viridian)"
                      stroke="var(--ink-line)"
                      strokeWidth={1.4}
                    />
                  ) : (
                    <circle
                      r={radius}
                      fill="var(--surface-card)"
                      stroke={borderColor}
                      strokeWidth={1.6}
                    />
                  )}

                  {/* Domain color pip */}
                  <circle
                    cx={0}
                    cy={-radius + 7}
                    r={2.5}
                    fill={isGroundedOrSynth ? "var(--oil-on-viridian)" : domainColor}
                    className="pointer-events-none"
                  />

                  {/* Inside Node Indicator */}
                  {isGroundedOrSynth ? (
                    node.status === "synthesized" ? (
                      <g
                        transform="translate(-7, -5)"
                        stroke="var(--oil-on-viridian)"
                        strokeWidth={2}
                        fill="none"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="pointer-events-none"
                      >
                        <circle cx="4" cy="4" r="2.2" />
                        <circle cx="10" cy="10" r="2.2" />
                        <path d="M5.6 5.6 L8.4 8.4" />
                      </g>
                    ) : (
                      <path
                        d="M -5 1 L -1.5 4.5 L 5.5 -3"
                        fill="none"
                        stroke="var(--oil-on-viridian)"
                        strokeWidth={2.2}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="pointer-events-none"
                      />
                    )
                  ) : node.status === "misaligned" ? (
                    <path
                      d="M -5 -4 L 5 6 M 5 -4 L -5 6"
                      fill="none"
                      stroke="var(--oil-sienna)"
                      strokeWidth={2.2}
                      strokeLinecap="round"
                      className="pointer-events-none"
                    />
                  ) : (
                    <circle
                      cx={0}
                      cy={1}
                      r={10}
                      fill="url(#dab-ochre)"
                      className="pointer-events-none"
                    />
                  )}

                  {/* Node Title Label (Caveat hand-inked, wrapped cleanly up to 2 lines) */}
                  {(() => {
                    const labelLines = wrapNodeLabel(node.concept_name);
                    return (
                      <>
                        {labelLines.length > 1 && <title>{node.concept_name}</title>}
                        <text
                          x={0}
                          y={radius + 22}
                          fill="var(--ink-primary)"
                          fontFamily="Caveat, cursive"
                          fontSize={19}
                          fontWeight="700"
                          textAnchor="middle"
                          className="pointer-events-none select-none"
                        >
                          {labelLines.length === 1
                            ? labelLines[0]
                            : labelLines.map((line, lineIdx) => (
                                <tspan key={lineIdx} x={0} dy={lineIdx === 0 ? 0 : 18}>
                                  {line}
                                </tspan>
                              ))}
                        </text>
                      </>
                    );
                  })()}
                </g>
              );
            })}
          </g>
        </svg>
      </div>

      {/* 4. Error State */}
      {graphQuery.isError && (
        <div
          role="alert"
          className="absolute inset-0 z-10 flex flex-col items-center justify-center p-6 text-center bg-[var(--bg-canvas)]/90 backdrop-blur-xs"
        >
          <div className="sketch-box p-4 mb-4 text-[var(--oil-sienna)] border-[var(--oil-sienna-border)]">
            <AlertCircle className="w-10 h-10" />
          </div>
          <h3 className="font-display text-2xl font-bold text-[var(--ink-primary)] tracking-tight">
            Failed to Load Knowledge Graph
          </h3>
          <p className="mt-2 font-serif text-sm text-[var(--ink-secondary)] max-w-md leading-relaxed">
            {graphQuery.error instanceof Error
              ? graphQuery.error.message
              : "An unexpected error occurred while loading your graph."}
          </p>
          <button type="button" onClick={() => void graphQuery.refetch()} className="mt-6 btn-ink">
            <RotateCcw className="w-4 h-4" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {/* 5. Empty State */}
      {nodes.length === 0 && !graphQuery.isPending && !graphQuery.isError && (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center p-6 text-center bg-[var(--bg-canvas)]/88 backdrop-blur-xs">
          <div className="sketch-box p-4 mb-4 text-[var(--oil-primary)]">
            <Network className="w-10 h-10" />
          </div>
          {isFilteredEmpty ? (
            <>
              <h3 className="font-display text-2xl font-bold text-[var(--ink-primary)] tracking-tight">
                No Concepts Match Active Filters
              </h3>
              <p className="mt-2 font-serif text-sm text-[var(--ink-secondary)] max-w-md leading-relaxed">
                No nodes in your atlas match the current status or domain filter.
              </p>
              <button type="button" onClick={resetFilters} className="mt-6 btn-ink">
                <RotateCcw className="w-4 h-4" />
                <span>Reset Filters</span>
              </button>
            </>
          ) : (
            <>
              <h3 className="font-display text-2xl font-bold text-[var(--ink-primary)] tracking-tight">
                Personal Knowledge Graph Empty
              </h3>
              <p className="mt-2 font-serif text-sm text-[var(--ink-secondary)] max-w-md leading-relaxed">
                Mint your first conceptual nodes into this atlas by teaching any concept from the
                Curated Feed to the Student AI.
              </p>
              {onNavigateCurated && (
                <button type="button" onClick={onNavigateCurated} className="mt-6 btn-brush">
                  <Sparkles className="w-4 h-4" />
                  <span>Explore Curated Feed</span>
                </button>
              )}
            </>
          )}
        </div>
      )}

      {/* 6. Node Inspector Slide-Over Panel */}
      <AnimatePresence>
        {selectedNode && (
          <motion.aside
            key={selectedNode.id}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 12 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            aria-label="Node Inspector"
            className="sketch-box absolute top-16 right-4 bottom-16 z-30 w-[calc(100%-2rem)] sm:w-96 p-5 flex flex-col gap-4 overflow-hidden"
          >
            <div className="shrink-0 flex items-start justify-between gap-2 border-b border-dashed border-[var(--border-hairline)] pb-3">
              <div>
                <span className="font-serif text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-muted)]">
                  {selectedNode.domain}
                </span>
                <h3 className="font-display text-xl font-bold text-[var(--ink-primary)] leading-snug">
                  {selectedNode.concept_name}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedNodeId(null)}
                aria-label="Close Inspector"
                className="p-1 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 min-h-0 overflow-y-auto pr-1 space-y-4">
              {/* Epistemic Status & Mechanisms Verified Pills */}
              <div className="flex items-center gap-2 flex-wrap">
                <span
                  className={`pigment-tag text-sm ${
                    selectedNode.status === "synthesized" || selectedNode.status === "grounded"
                      ? "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]"
                      : selectedNode.status === "forming"
                        ? "bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)]"
                        : "bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)]"
                  }`}
                >
                  {selectedNode.status === "synthesized" ? (
                    <GitMerge className="w-3.5 h-3.5" />
                  ) : selectedNode.status === "grounded" ? (
                    <CheckCircle2 className="w-3.5 h-3.5" />
                  ) : selectedNode.status === "forming" ? (
                    <Clock className="w-3.5 h-3.5" />
                  ) : (
                    <AlertCircle className="w-3.5 h-3.5" />
                  )}
                  <span>{STATUS_LABELS[selectedNode.status]}</span>
                </span>

                {(selectedNode.total_pillars ?? 0) > 0 && (
                  <span className="text-xs px-2.5 py-1 bg-[var(--surface-well)] border border-[var(--border-hairline)] rounded-full text-[var(--ink-primary)]">
                    <span className="font-mono font-semibold">
                      {selectedNode.verified_pillar_indices?.length ?? 0} /{" "}
                      {selectedNode.total_pillars}
                    </span>{" "}
                    Mechanisms Verified
                  </span>
                )}
              </div>

              {/* Core Synthesis */}
              <div className="space-y-1.5">
                <span className="font-serif text-xs font-semibold text-[var(--ink-muted)] block">
                  Core Synthesis
                </span>
                <p className="font-serif text-sm text-[var(--ink-primary)] leading-relaxed bg-[var(--surface-well)] p-3 rounded-xl border border-[var(--border-faint)]">
                  {selectedNode.summary}
                </p>
              </div>

              {/* Connected Synapses */}
              <div className="space-y-2">
                <span className="font-serif text-xs font-semibold text-[var(--ink-muted)] block">
                  Connected Synapses (
                  <span className="font-mono">{connectedEdgesForSelectedNode.length}</span>)
                </span>
                {connectedEdgesForSelectedNode.length === 0 ? (
                  <p className="font-serif text-xs text-[var(--ink-muted)] italic">
                    No semantic synapses linked yet. Ground related concepts to synthesize edges.
                  </p>
                ) : (
                  <ul className="space-y-2 max-h-40 overflow-y-auto pr-1">
                    {connectedEdgesForSelectedNode.map((edge) => {
                      const isSource = edge.source_node_id === selectedNode.id;
                      const peerName = isSource
                        ? edge.target_concept_name
                        : edge.source_concept_name;
                      return (
                        <li key={edge.id}>
                          <button
                            type="button"
                            onClick={() => setSelectedEdgeId(edge.id)}
                            className="w-full text-left p-2.5 bg-[var(--surface-well)] hover:bg-[var(--surface-hover)] rounded-xl border border-[var(--border-faint)] cursor-pointer transition-colors space-y-1 focus:outline-none focus:ring-1 focus:ring-[var(--oil-primary)]"
                          >
                            <div className="flex items-center justify-between text-xs">
                              <span className="font-medium text-[var(--ink-primary)] truncate">
                                {peerName}
                              </span>
                              <span className="font-serif text-[11px] font-semibold text-[var(--oil-primary)] shrink-0">
                                {edge.relation_type}
                              </span>
                            </div>
                            <p className="font-serif text-xs text-[var(--ink-secondary)] line-clamp-2">
                              {edge.explanation}
                            </p>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </div>

            {/* Action CTA */}
            {selectedNode.source_id && onStartTeachingSource && (
              <div className="shrink-0 pt-3 border-t border-dashed border-[var(--border-hairline)]">
                <button
                  type="button"
                  onClick={() => onStartTeachingSource(selectedNode.source_id!)}
                  className="w-full btn-brush"
                >
                  <Sparkles className="w-4 h-4" />
                  <span>
                    {selectedNode.status === "grounded" || selectedNode.status === "synthesized"
                      ? "Reinforce Concept"
                      : "Continue & Ground"}
                  </span>
                </button>
              </div>
            )}
          </motion.aside>
        )}
      </AnimatePresence>

      {/* 7. Relationship Inspector Card */}
      <AnimatePresence>
        {selectedEdge && (
          <motion.aside
            key={selectedEdge.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 12 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            aria-label="Relationship Inspector"
            className="sketch-box-alt absolute bottom-4 left-4 z-30 max-w-sm sm:max-w-md p-4 space-y-2.5"
          >
            <div className="flex items-start justify-between gap-2 border-b border-dashed border-[var(--border-hairline)] pb-2">
              <div className="flex items-center gap-2 font-display text-sm font-bold text-[var(--ink-primary)]">
                <span className="text-[var(--oil-primary)]">
                  {selectedEdge.source_concept_name}
                </span>
                <ArrowRight className="w-3.5 h-3.5 text-[var(--ink-muted)] shrink-0" />
                <span className="text-[var(--oil-primary)]">
                  {selectedEdge.target_concept_name}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setSelectedEdgeId(null)}
                aria-label="Close Relationship Inspector"
                className="p-1 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="flex items-center gap-2">
              <span className="pigment-tag text-sm bg-[var(--oil-primary-wash)] text-[var(--oil-primary)]">
                {selectedEdge.relation_type}
              </span>
              <span className="font-mono text-[11px] text-[var(--ink-muted)]">
                Weight: {selectedEdge.weight.toFixed(2)}
              </span>
            </div>

            <p className="font-serif text-xs sm:text-sm text-[var(--ink-primary)] leading-relaxed bg-[var(--surface-well)] p-2.5 rounded-xl border border-[var(--border-faint)]">
              {selectedEdge.explanation}
            </p>
          </motion.aside>
        )}
      </AnimatePresence>
    </div>
  );
}
