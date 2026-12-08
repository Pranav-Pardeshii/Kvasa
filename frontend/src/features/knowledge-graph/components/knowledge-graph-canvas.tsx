import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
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
  onStartTeachingSource?: (sourceId: string) => void;
  onNavigateCurated?: () => void;
}

interface NodePosition {
  x: number;
  y: number;
}

const DOMAIN_COLORS: Record<string, string> = {
  tech: "#38BDF8",
  science: "#06B6D4",
  psychology: "#A855F7",
  economics: "#10B981",
  philosophy: "#F59E0B",
};

const STATUS_BORDER_COLORS: Record<ConceptNodeStatus, string> = {
  synthesized: "#10B981",
  grounded: "#10B981",
  forming: "#F59E0B",
  misaligned: "#F43F5E",
};

const STATUS_GLOW_COLORS: Record<ConceptNodeStatus, string> = {
  synthesized: "rgba(16, 185, 129, 0.45)",
  grounded: "rgba(16, 185, 129, 0.3)",
  forming: "rgba(245, 158, 11, 0.3)",
  misaligned: "rgba(244, 63, 94, 0.35)",
};

const STATUS_LABELS: Record<ConceptNodeStatus, string> = {
  synthesized: "Synthesized",
  grounded: "Grounded",
  forming: "Forming",
  misaligned: "Misaligned",
};

export function KnowledgeGraphCanvas({
  initialStatusFilter = "all",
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
  const nodes = graphData?.nodes ?? [];
  const edges = graphData?.edges ?? [];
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
      const next = { ...prev };
      const containerWidth = containerRef.current?.clientWidth || 0;
      const containerHeight = containerRef.current?.clientHeight || 0;
      const centerX = containerWidth > 0 ? Math.round(containerWidth / 2) : 450;
      const centerY = containerHeight > 0 ? Math.round(containerHeight / 2) : 320;
      const radius = Math.min(260, Math.min(centerX, centerY) * 0.7, 120 + nodes.length * 20);

      nodes.forEach((node, i) => {
        if (!next[node.id]) {
          if (nodes.length === 1) {
            next[node.id] = { x: centerX, y: centerY };
          } else {
            const angle = (2 * Math.PI * i) / nodes.length - Math.PI / 2;
            const r = radius + (i % 2 === 0 ? 0 : 35);
            next[node.id] = {
              x: Math.round(centerX + r * Math.cos(angle)),
              y: Math.round(centerY + r * Math.sin(angle)),
            };
          }
        }
      });
      return next;
    });
  }, [nodes]);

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
    setSelectedNodeId(nodeId);
    setSelectedEdgeId(null);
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

  const totalGrounded = stats.grounded_count + stats.synthesized_count;

  return (
    <div
      ref={containerRef}
      className="relative w-full min-h-[660px] h-[720px] rounded-2xl border border-[#27272A] overflow-hidden bg-[#09090B] select-none font-sans"
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
    >
      {/* 1. Responsive Top HUD: Filters & Real-Time Vault Telemetry */}
      <div className="absolute top-4 left-4 right-4 z-20 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2 pointer-events-none">
        <div className="pointer-events-auto flex flex-wrap items-center gap-2 bg-[#121215]/90 backdrop-blur-md p-2 rounded-xl border border-[#27272A] shadow-xl">
          <div
            className="flex flex-wrap items-center gap-1"
            role="radiogroup"
            aria-label="Status filter"
          >
            <button
              type="button"
              onClick={() => setStatusFilter("all")}
              className={`px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "all"
                  ? "bg-[#27272A] text-[#FAFAFA]"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B]"
              }`}
            >
              All
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("synthesized")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "synthesized"
                  ? "bg-[#10B981]/20 text-[#10B981] border border-[#10B981]/40"
                  : "text-[#A1A1AA] hover:text-[#10B981] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#10B981]" />
              Synthesized
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("grounded")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "grounded"
                  ? "bg-[#10B981]/20 text-[#10B981] border border-[#10B981]/40"
                  : "text-[#A1A1AA] hover:text-[#10B981] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#10B981]" />
              Grounded
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("forming")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "forming"
                  ? "bg-[#F59E0B]/20 text-[#F59E0B] border border-[#F59E0B]/40"
                  : "text-[#A1A1AA] hover:text-[#F59E0B] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#F59E0B]" />
              Forming
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("misaligned")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "misaligned"
                  ? "bg-[#F43F5E]/20 text-[#F43F5E] border border-[#F43F5E]/40"
                  : "text-[#A1A1AA] hover:text-[#F43F5E] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#F43F5E]" />
              Misaligned
            </button>
          </div>

          <div className="h-4 w-px bg-[#27272A] mx-1 hidden sm:block" />

          <select
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value as DomainType | "all")}
            aria-label="Filter by Domain"
            className="bg-[#18181B] text-xs text-[#FAFAFA] border border-[#27272A] rounded-lg px-2.5 py-1 focus:outline-none focus:ring-1 focus:ring-[#10B981]"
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
        <div className="pointer-events-auto flex items-center gap-3 bg-[#121215]/90 backdrop-blur-md px-3.5 py-1.5 rounded-xl border border-[#27272A] text-xs shadow-xl self-start sm:self-auto">
          <span className="text-[#10B981] font-medium flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span className="font-mono">{totalGrounded}</span> Grounded
          </span>
          <span className="text-[#27272A]">•</span>
          <span className="text-[#F59E0B] font-medium flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5" />
            <span className="font-mono">{stats.forming_count}</span> Forming
          </span>
          <span className="text-[#27272A]">•</span>
          <span className="text-[#FAFAFA] font-medium flex items-center gap-1.5">
            <Network className="w-3.5 h-3.5 text-[#10B981]" />
            <span className="font-mono">{stats.total_edges}</span> Synapses
          </span>
        </div>
      </div>

      {/* 2. Camera Controls */}
      <div className="absolute bottom-4 right-4 z-20 flex items-center gap-1 bg-[#121215]/90 backdrop-blur-md p-1.5 rounded-xl border border-[#27272A] shadow-xl">
        <button
          type="button"
          onClick={() => setZoom((z) => Math.min(2.5, z + 0.15))}
          title="Zoom In"
          aria-label="Zoom In"
          className="p-1.5 text-[#A1A1AA] hover:text-white hover:bg-[#18181B] rounded-lg transition-colors"
        >
          <ZoomIn className="w-4 h-4" />
        </button>
        <button
          type="button"
          onClick={() => setZoom((z) => Math.max(0.4, z - 0.15))}
          title="Zoom Out"
          aria-label="Zoom Out"
          className="p-1.5 text-[#A1A1AA] hover:text-white hover:bg-[#18181B] rounded-lg transition-colors"
        >
          <ZoomOut className="w-4 h-4" />
        </button>
        <button
          type="button"
          onClick={resetCamera}
          title="Reset Camera"
          aria-label="Reset Camera"
          className="p-1.5 text-[#A1A1AA] hover:text-white hover:bg-[#18181B] rounded-lg transition-colors"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
      </div>

      {/* 3. Canvas SVG Surface */}
      <div
        className="w-full h-full bg-cognitive-grid cursor-grab active:cursor-grabbing"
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
            <marker
              id="edge-arrow"
              viewBox="0 0 10 10"
              refX="10"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#3F3F46" />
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
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#10B981" />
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
                isEdgeSelected || isConnectedToSelectedNode ? "#10B981" : "#3F3F46";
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
                    strokeDasharray={edge.relation_type === "contrasts_with" ? "4,4" : undefined}
                    onClick={(e) => handleEdgeClick(e, edge)}
                  />
                  {(isEdgeSelected || isConnectedToSelectedNode) && (
                    <text
                      x={curveX}
                      y={curveY}
                      fill="#A1A1AA"
                      fontSize={9}
                      fontFamily="JetBrains Mono, monospace"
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
              const borderColor = STATUS_BORDER_COLORS[node.status] ?? "#F59E0B";
              const glowColor = STATUS_GLOW_COLORS[node.status] ?? "rgba(245, 158, 11, 0.3)";
              const domainColor = DOMAIN_COLORS[node.domain] ?? "#38BDF8";

              // Scale node radius by connection centrality (edge_count)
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
                  {/* Outer segmented pillar verification ring */}
                  {totalPillars > 0 ? (
                    <g
                      data-testid={`segmented-ring-${node.id}`}
                      style={{
                        filter: isSelected
                          ? `drop-shadow(0 0 10px ${glowColor})`
                          : `drop-shadow(0 0 4px ${glowColor})`,
                      }}
                    >
                      {Array.from({ length: totalPillars }, (_, idx) => {
                        const isVerified = verifiedSet.has(idx);
                        const angle = -90 + (360 / totalPillars) * idx;
                        const segColor = isVerified
                          ? "#10B981"
                          : node.status === "misaligned"
                            ? "#F43F5E"
                            : "#27272A";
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
                      style={{
                        filter: `drop-shadow(0 0 ${isSelected ? "10px" : "5px"} ${glowColor})`,
                      }}
                    />
                  )}

                  {/* Node solid obsidian body */}
                  <circle
                    r={radius}
                    fill="#121215"
                    stroke={borderColor}
                    strokeWidth={1.5}
                    className="transition-transform duration-150 hover:scale-105"
                  />

                  {/* Domain color pip */}
                  <circle
                    cx={0}
                    cy={-radius + 7}
                    r={2.5}
                    fill={domainColor}
                    className="pointer-events-none"
                  />

                  {/* Inside Node Indicator: Minimal geometric SVG glyph per epistemic state */}
                  {isGroundedOrSynth ? (
                    node.status === "synthesized" ? (
                      <g
                        transform="translate(-7, -5)"
                        stroke="#10B981"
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
                        stroke="#10B981"
                        strokeWidth={2.2}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="pointer-events-none"
                      />
                    )
                  ) : node.status === "misaligned" ? (
                    <path
                      d="M -4 -3 L 4 5 M 4 -3 L -4 5"
                      fill="none"
                      stroke="#F43F5E"
                      strokeWidth={2}
                      strokeLinecap="round"
                      className="pointer-events-none"
                    />
                  ) : (
                    <circle
                      cx={0}
                      cy={1}
                      r={5}
                      fill="none"
                      stroke="#F59E0B"
                      strokeWidth={2}
                      className="pointer-events-none"
                    />
                  )}

                  {/* Node Title Label */}
                  <text
                    x={0}
                    y={radius + 18}
                    fill={isSelected ? "#FAFAFA" : "#A1A1AA"}
                    fontSize={11}
                    fontWeight={isSelected ? "600" : "500"}
                    textAnchor="middle"
                    className="pointer-events-none select-none drop-shadow-md"
                  >
                    {node.concept_name.length > 24
                      ? `${node.concept_name.slice(0, 22)}…`
                      : node.concept_name}
                  </text>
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
          className="absolute inset-0 z-10 flex flex-col items-center justify-center p-6 text-center bg-[#09090B]/90 backdrop-blur-sm"
        >
          <div className="p-4 rounded-2xl bg-[#121215] border border-rose-900/60 mb-4 text-[#F43F5E] shadow-xl">
            <AlertCircle className="w-10 h-10" />
          </div>
          <h3 className="text-lg font-bold text-[#FAFAFA] tracking-tight">
            Failed to Load Knowledge Graph
          </h3>
          <p className="mt-2 text-xs sm:text-sm text-[#A1A1AA] max-w-md leading-relaxed">
            {graphQuery.error instanceof Error
              ? graphQuery.error.message
              : "An unexpected error occurred while loading your graph."}
          </p>
          <button
            type="button"
            onClick={() => void graphQuery.refetch()}
            className="mt-6 flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-xs font-semibold shadow-lg transition-all active:scale-[0.98]"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {/* 5. Empty State */}
      {nodes.length === 0 && !graphQuery.isPending && !graphQuery.isError && (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center p-6 text-center bg-[#09090B]/85 backdrop-blur-sm">
          <div className="p-4 rounded-2xl bg-[#121215] border border-[#27272A] mb-4 text-[#10B981] shadow-xl">
            <Network className="w-10 h-10" />
          </div>
          <h3 className="text-lg font-bold text-[#FAFAFA] tracking-tight">
            Personal Knowledge Graph Empty
          </h3>
          <p className="mt-2 text-xs sm:text-sm text-[#A1A1AA] max-w-md leading-relaxed">
            Mint your first conceptual nodes into this obsidian canvas by teaching any concept from
            the Curated Feed to the Student AI.
          </p>
          {onNavigateCurated && (
            <button
              type="button"
              onClick={onNavigateCurated}
              className="mt-6 flex items-center gap-2 px-5 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow-lg transition-all active:scale-[0.98]"
            >
              <Sparkles className="w-4 h-4" />
              <span>Explore Curated Feed</span>
            </button>
          )}
        </div>
      )}

      {/* 5. Node Inspector Slide-Over Panel */}
      {selectedNode && (
        <aside
          aria-label="Node Inspector"
          className="absolute top-16 right-4 bottom-16 z-30 w-80 sm:w-96 bg-[#121215]/95 backdrop-blur-lg border border-[#27272A] rounded-2xl p-5 shadow-2xl flex flex-col justify-between overflow-y-auto"
        >
          <div className="space-y-4">
            <div className="flex items-start justify-between gap-2 border-b border-[#18181B] pb-3">
              <div>
                <span className="text-[11px] font-medium uppercase tracking-wider text-[#A1A1AA]">
                  {selectedNode.domain}
                </span>
                <h3 className="text-base font-bold text-[#FAFAFA] leading-snug">
                  {selectedNode.concept_name}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedNodeId(null)}
                aria-label="Close Inspector"
                className="p-1 text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] rounded-lg transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Epistemic Status & Mechanisms Verified Pills */}
            <div className="flex items-center gap-2 flex-wrap">
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                  selectedNode.status === "synthesized" || selectedNode.status === "grounded"
                    ? "bg-[#10B981]/20 text-[#10B981] border-[#10B981]/40"
                    : selectedNode.status === "forming"
                      ? "bg-[#F59E0B]/20 text-[#F59E0B] border-[#F59E0B]/40"
                      : "bg-[#F43F5E]/20 text-[#F43F5E] border-[#F43F5E]/40"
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
                <span className="text-xs px-2.5 py-1 bg-[#18181B] border border-[#27272A] rounded-full text-[#FAFAFA]">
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
              <span className="text-xs font-medium text-[#71717A] block">Core Synthesis</span>
              <p className="text-xs text-[#FAFAFA] leading-relaxed bg-[#18181B] p-3 rounded-xl border border-[#27272A]">
                {selectedNode.summary}
              </p>
            </div>

            {/* Connected Synapses */}
            <div className="space-y-2">
              <span className="text-xs font-medium text-[#71717A] block">
                Connected Synapses (
                <span className="font-mono">{connectedEdgesForSelectedNode.length}</span>)
              </span>
              {connectedEdgesForSelectedNode.length === 0 ? (
                <p className="text-xs text-[#71717A] italic">
                  No semantic synapses linked yet. Ground related concepts to synthesize edges.
                </p>
              ) : (
                <ul className="space-y-2 max-h-40 overflow-y-auto pr-1">
                  {connectedEdgesForSelectedNode.map((edge) => {
                    const isSource = edge.source_node_id === selectedNode.id;
                    const peerName = isSource ? edge.target_concept_name : edge.source_concept_name;
                    return (
                      <li key={edge.id}>
                        <button
                          type="button"
                          onClick={() => setSelectedEdgeId(edge.id)}
                          className="w-full text-left p-2.5 bg-[#18181B] hover:bg-[#27272A] rounded-xl border border-[#27272A] cursor-pointer transition-colors space-y-1 focus:outline-none focus:ring-1 focus:ring-[#10B981]"
                        >
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-medium text-[#FAFAFA] truncate">{peerName}</span>
                            <span className="text-[11px] text-[#10B981] shrink-0">
                              {edge.relation_type}
                            </span>
                          </div>
                          <p className="text-[11px] text-[#A1A1AA] line-clamp-2">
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
            <div className="pt-4 border-t border-[#18181B]">
              <button
                type="button"
                onClick={() => onStartTeachingSource(selectedNode.source_id!)}
                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow-lg transition-all active:scale-[0.98]"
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
        </aside>
      )}

      {/* 6. Relationship Inspector Card */}
      {selectedEdge && (
        <aside
          aria-label="Relationship Inspector"
          className="absolute bottom-4 left-4 z-30 max-w-sm sm:max-w-md bg-[#121215]/95 backdrop-blur-lg border border-[#27272A] rounded-2xl p-4 shadow-2xl space-y-2.5"
        >
          <div className="flex items-start justify-between gap-2 border-b border-[#18181B] pb-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-[#FAFAFA]">
              <span className="text-[#10B981]">{selectedEdge.source_concept_name}</span>
              <ArrowRight className="w-3.5 h-3.5 text-[#71717A] shrink-0" />
              <span className="text-[#10B981]">{selectedEdge.target_concept_name}</span>
            </div>
            <button
              type="button"
              onClick={() => setSelectedEdgeId(null)}
              aria-label="Close Relationship Inspector"
              className="p-1 text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] rounded-lg transition-colors"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-[11px] px-2 py-0.5 bg-[#18181B] border border-[#27272A] text-[#10B981] rounded-md font-medium">
              {selectedEdge.relation_type}
            </span>
            <span className="font-mono text-[11px] text-[#A1A1AA]">
              Weight: {selectedEdge.weight.toFixed(2)}
            </span>
          </div>

          <p className="text-xs text-[#FAFAFA] leading-relaxed bg-[#18181B] p-2.5 rounded-xl border border-[#27272A]">
            {selectedEdge.explanation}
          </p>
        </aside>
      )}
    </div>
  );
}
