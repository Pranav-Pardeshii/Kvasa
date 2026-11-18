import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Network,
  RotateCcw,
  Sparkles,
  X,
  Zap,
  ZoomIn,
  ZoomOut,
} from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import type { DomainType } from "../../sources/api/sources-api";
import { getKnowledgeGraph } from "../api/graph-api";
import type { ConceptEdgeResponse, ConceptNodeStatus } from "../types/graph-types";

interface KnowledgeGraphCanvasProps {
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
  mastered: "#10B981",
  partial: "#F59E0B",
  misconception: "#F43F5E",
};

const STATUS_GLOW_COLORS: Record<ConceptNodeStatus, string> = {
  mastered: "rgba(16, 185, 129, 0.35)",
  partial: "rgba(245, 158, 11, 0.35)",
  misconception: "rgba(244, 63, 94, 0.35)",
};

export function KnowledgeGraphCanvas({
  onStartTeachingSource,
  onNavigateCurated,
}: KnowledgeGraphCanvasProps) {
  const { session } = useAuth();
  const token = session?.access_token ?? "";

  // HUD Filter States
  const [statusFilter, setStatusFilter] = useState<ConceptNodeStatus | "all">("all");
  const [domainFilter, setDomainFilter] = useState<DomainType | "all">("all");

  // Selection states
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);

  // Viewport transforms (Pan & Zoom)
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const panStartRef = useRef({ x: 0, y: 0 });

  // Node Positions and Dragging
  const [nodePositions, setNodePositions] = useState<Record<string, NodePosition>>({});
  const [draggedNodeId, setDraggedNodeId] = useState<string | null>(null);
  const dragStartRef = useRef({ mouseX: 0, mouseY: 0, nodeX: 0, nodeY: 0 });

  const containerRef = useRef<HTMLDivElement>(null);

  // TanStack Query for Knowledge Graph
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
    mastered_count: 0,
    partial_count: 0,
    misconception_count: 0,
    total_edges: 0,
  };
  const userProfile = graphData?.user_profile;

  // Initialize radial layout for nodes when data arrives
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

  // Selected node details
  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  // Selected edge details
  const selectedEdge = useMemo(
    () => edges.find((e) => e.id === selectedEdgeId) ?? null,
    [edges, selectedEdgeId],
  );

  // Edges connected to selected node
  const connectedEdgesForSelectedNode = useMemo(() => {
    if (!selectedNodeId) return [];
    return edges.filter(
      (e) => e.source_node_id === selectedNodeId || e.target_node_id === selectedNodeId,
    );
  }, [edges, selectedNodeId]);

  // Pan handlers
  const handleCanvasPointerDown = (e: React.PointerEvent) => {
    if ((e.target as HTMLElement).tagName !== "svg" && (e.target as HTMLElement).id !== "canvas-bg")
      return;
    const clientX = typeof e.clientX === "number" && !isNaN(e.clientX) ? e.clientX : 0;
    const clientY = typeof e.clientY === "number" && !isNaN(e.clientY) ? e.clientY : 0;
    setIsPanning(true);
    panStartRef.current = { x: clientX - pan.x, y: clientY - pan.y };
  };

  const handlePointerMove = useCallback(
    (e: React.PointerEvent) => {
      const clientX = typeof e.clientX === "number" && !isNaN(e.clientX) ? e.clientX : 0;
      const clientY = typeof e.clientY === "number" && !isNaN(e.clientY) ? e.clientY : 0;
      if (draggedNodeId) {
        const dx = (clientX - dragStartRef.current.mouseX) / (zoom || 1);
        const dy = (clientY - dragStartRef.current.mouseY) / (zoom || 1);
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

  return (
    <div
      ref={containerRef}
      className="relative w-full min-h-[660px] h-[720px] rounded-2xl border border-[#27272A] overflow-hidden bg-[#09090B] select-none font-sans"
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
    >
      {/* 1 & 2. Responsive Top HUD: Filters & Telemetry */}
      <div className="absolute top-4 left-4 right-4 z-20 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2 pointer-events-none">
        {/* Status & Domain Filters */}
        <div className="pointer-events-auto flex flex-wrap items-center gap-2 bg-[#121215]/90 backdrop-blur-md p-2 rounded-xl border border-[#27272A] shadow-xl">
          {/* Status Pills */}
          <div className="flex items-center space-x-1" role="radiogroup" aria-label="Status filter">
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
              onClick={() => setStatusFilter("mastered")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "mastered"
                  ? "bg-[#10B981]/20 text-[#10B981] border border-[#10B981]/40"
                  : "text-[#A1A1AA] hover:text-[#10B981] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#10B981]" />
              Mastered
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("partial")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "partial"
                  ? "bg-[#F59E0B]/20 text-[#F59E0B] border border-[#F59E0B]/40"
                  : "text-[#A1A1AA] hover:text-[#F59E0B] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#F59E0B]" />
              Partial
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter("misconception")}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                statusFilter === "misconception"
                  ? "bg-[#F43F5E]/20 text-[#F43F5E] border border-[#F43F5E]/40"
                  : "text-[#A1A1AA] hover:text-[#F43F5E] hover:bg-[#18181B]"
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-[#F43F5E]" />
              Misconception
            </button>
          </div>

          <div className="h-4 w-px bg-[#27272A] mx-1" />

          {/* Domain Selector */}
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

        {/* Telemetry */}
        <div className="pointer-events-auto flex items-center gap-3 bg-[#121215]/90 backdrop-blur-md px-3.5 py-1.5 rounded-xl border border-[#27272A] text-xs shadow-xl self-start sm:self-auto">
          <span className="text-[#10B981] font-medium flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5" />
            {stats.mastered_count} Mastered
          </span>
          <span className="text-[#27272A]">•</span>
          <span className="text-[#FAFAFA] font-medium flex items-center gap-1">
            <Network className="w-3.5 h-3.5 text-[#10B981]" />
            {stats.total_edges} Synapses
          </span>
          {userProfile && (
            <>
              <span className="text-[#27272A]">•</span>
              <span className="text-[#A1A1AA] font-mono">LVL {userProfile.student_level}</span>
              <span className="text-[#27272A]">•</span>
              <span className="text-[#F59E0B] font-mono font-semibold flex items-center gap-0.5">
                <Zap className="w-3.5 h-3.5 fill-[#F59E0B]" />
                {userProfile.xp} XP
              </span>
            </>
          )}
        </div>
      </div>

      {/* 3. HUD BOTTOM-RIGHT: Camera Controls */}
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

      {/* 4. Canvas SVG Surface */}
      <div
        className="w-full h-full bg-cognitive-grid cursor-grab active:cursor-grabbing"
        onPointerDown={handleCanvasPointerDown}
      >
        <svg
          id="canvas-bg"
          className="w-full h-full"
          style={{ width: "100%", height: "100%" }}
          onClick={() => {
            setSelectedNodeId(null);
            setSelectedEdgeId(null);
          }}
        >
          <defs>
            {/* Arrow Marker for Directed Edges */}
            <marker
              id="edge-arrow"
              viewBox="0 0 10 10"
              refX="18"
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
              refX="18"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#10B981" />
            </marker>
            <marker
              id="edge-arrow-selected"
              viewBox="0 0 10 10"
              refX="18"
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

              const isEdgeSelected = edge.id === selectedEdgeId;
              const isConnectedToSelectedNode =
                selectedNodeId === edge.source_node_id || selectedNodeId === edge.target_node_id;

              // Quadratic bezier curve with slight curvature
              const midX = (srcPos.x + tgtPos.x) / 2;
              const midY = (srcPos.y + tgtPos.y) / 2;
              const dx = tgtPos.x - srcPos.x;
              const dy = tgtPos.y - srcPos.y;
              const curveX = midX - dy * 0.15;
              const curveY = midY + dx * 0.15;

              const strokeColor = isEdgeSelected
                ? "#10B981"
                : isConnectedToSelectedNode
                  ? "#10B981"
                  : "#3F3F46";
              const strokeWidth = isEdgeSelected ? 2.5 : isConnectedToSelectedNode ? 2.0 : 1.5;
              const markerId = isEdgeSelected
                ? "url(#edge-arrow-selected)"
                : isConnectedToSelectedNode
                  ? "url(#edge-arrow-active)"
                  : "url(#edge-arrow)";

              return (
                <g key={edge.id} className="cursor-pointer">
                  {/* Invisible thick path for easy click hit detection */}
                  <path
                    data-testid={`edge-hit-${edge.id}`}
                    aria-label={`edge ${edge.relation_type}`}
                    d={`M ${srcPos.x} ${srcPos.y} Q ${curveX} ${curveY} ${tgtPos.x} ${tgtPos.y}`}
                    fill="none"
                    stroke="transparent"
                    strokeWidth={16}
                    onClick={(e) => handleEdgeClick(e, edge)}
                  />
                  {/* Visible rendered path */}
                  <path
                    d={`M ${srcPos.x} ${srcPos.y} Q ${curveX} ${curveY} ${tgtPos.x} ${tgtPos.y}`}
                    fill="none"
                    stroke={strokeColor}
                    strokeWidth={strokeWidth}
                    markerEnd={markerId}
                    strokeDasharray={edge.relation_type === "contrasts_with" ? "4,4" : undefined}
                    onClick={(e) => handleEdgeClick(e, edge)}
                  />
                  {/* Relation label badge */}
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
              const glowColor = STATUS_GLOW_COLORS[node.status] ?? "rgba(245, 158, 11, 0.35)";
              const domainColor = DOMAIN_COLORS[node.domain] ?? "#38BDF8";

              // Diameter scales with mastery score (38px to 52px diameter)
              const radius = 19 + Math.round((node.mastery_score / 100) * 7);

              return (
                <g
                  key={node.id}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  className="cursor-pointer"
                  onPointerDown={(e) => handleNodePointerDown(e, node.id)}
                >
                  {/* Outer halo / glow ring */}
                  <circle
                    r={radius + (isSelected ? 6 : 3)}
                    fill="none"
                    stroke={borderColor}
                    strokeWidth={isSelected ? 3 : 1.5}
                    style={{
                      filter: `drop-shadow(0 0 ${isSelected ? "12px" : "6px"} ${glowColor})`,
                    }}
                  />

                  {/* Node solid circle */}
                  <circle
                    r={radius}
                    fill="#121215"
                    stroke={borderColor}
                    strokeWidth={2}
                    className="transition-transform duration-150 hover:scale-105"
                  />

                  {/* Domain color pip inside node */}
                  <circle
                    cx={0}
                    cy={-radius + 8}
                    r={3}
                    fill={domainColor}
                    className="pointer-events-none"
                  />

                  {/* Score badge centered inside node */}
                  <text
                    x={0}
                    y={radius > 22 ? 3 : 2}
                    fill="#FAFAFA"
                    fontSize={11}
                    fontFamily="JetBrains Mono, monospace"
                    fontWeight="600"
                    textAnchor="middle"
                    className="pointer-events-none select-none"
                  >
                    {node.mastery_score}%
                  </text>

                  {/* Node Title Label beneath node */}
                  <text
                    x={0}
                    y={radius + 16}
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

      {/* 5. EMPTY STATE: When no nodes exist in graph */}
      {nodes.length === 0 && !graphQuery.isPending && (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center p-6 text-center bg-[#09090B]/85 backdrop-blur-sm">
          <div className="p-4 rounded-2xl bg-[#121215] border border-[#27272A] mb-4 text-[#10B981] shadow-xl">
            <Network className="w-10 h-10" />
          </div>
          <h3 className="text-lg font-bold text-[#FAFAFA] tracking-tight">
            Personal Knowledge Graph Empty
          </h3>
          <p className="mt-2 text-xs sm:text-sm text-[#A1A1AA] max-w-md leading-relaxed">
            Mint your first conceptual nodes into this obsidian canvas by explaining any concept
            from the Curated Feed to the Student AI and achieving mastery.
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

      {/* 6. NODE INSPECTOR SLIDE-OVER PANEL */}
      {selectedNode && (
        <aside
          aria-label="Node Inspector"
          className="absolute top-16 right-4 bottom-16 z-30 w-80 sm:w-96 bg-[#121215]/95 backdrop-blur-lg border border-[#27272A] rounded-2xl p-5 shadow-2xl flex flex-col justify-between overflow-y-auto"
        >
          <div className="space-y-4">
            <div className="flex items-start justify-between gap-2 border-b border-[#18181B] pb-3">
              <div>
                <span className="font-mono text-[10px] uppercase tracking-wider text-[#A1A1AA]">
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

            {/* Status & Score Pills */}
            <div className="flex items-center gap-2 flex-wrap">
              <span
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                  selectedNode.status === "mastered"
                    ? "bg-[#10B981]/20 text-[#10B981] border-[#10B981]/40"
                    : selectedNode.status === "partial"
                      ? "bg-[#F59E0B]/20 text-[#F59E0B] border-[#F59E0B]/40"
                      : "bg-[#F43F5E]/20 text-[#F43F5E] border-[#F43F5E]/40"
                }`}
              >
                {selectedNode.status === "mastered" ? (
                  <CheckCircle2 className="w-3.5 h-3.5" />
                ) : selectedNode.status === "partial" ? (
                  <Clock className="w-3.5 h-3.5" />
                ) : (
                  <AlertCircle className="w-3.5 h-3.5" />
                )}
                <span className="capitalize">{selectedNode.status}</span>
              </span>

              <span className="font-mono text-xs px-2.5 py-1 bg-[#18181B] border border-[#27272A] rounded-full text-[#FAFAFA]">
                {selectedNode.mastery_score}% Mastery
              </span>

              {(selectedNode.total_pillars ?? 0) > 0 && (
                <span className="font-mono text-xs px-2.5 py-1 bg-[#18181B] border border-[#27272A] rounded-full text-[#FAFAFA]">
                  {selectedNode.mastered_pillar_indices?.length ?? 0} / {selectedNode.total_pillars}{" "}
                  Pillars
                </span>
              )}
            </div>

            {/* Summary */}
            <div className="space-y-1">
              <span className="font-mono text-[10px] uppercase tracking-widest text-[#71717A]">
                Core Synthesis
              </span>
              <p className="text-xs text-[#FAFAFA] leading-relaxed bg-[#18181B] p-3 rounded-xl border border-[#27272A]">
                {selectedNode.summary}
              </p>
            </div>

            {/* Connected Edges */}
            <div className="space-y-2">
              <span className="font-mono text-[10px] uppercase tracking-widest text-[#71717A]">
                Semantic Connections ({connectedEdgesForSelectedNode.length})
              </span>
              {connectedEdgesForSelectedNode.length === 0 ? (
                <p className="text-xs text-[#71717A] italic">
                  No semantic synapses linked yet. Master related concepts to synthesize edges.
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
                            <span className="font-mono text-[10px] text-[#10B981]">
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

          {/* Action CTA: Teach / Reinforce Concept */}
          {selectedNode.source_id && onStartTeachingSource && (
            <div className="pt-4 border-t border-[#18181B]">
              <button
                type="button"
                onClick={() => onStartTeachingSource(selectedNode.source_id!)}
                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow-lg transition-all active:scale-[0.98]"
              >
                <Sparkles className="w-4 h-4" />
                <span>
                  {selectedNode.status === "mastered"
                    ? "Reinforce Concept"
                    : "Continue & Reinforce"}
                </span>
              </button>
            </div>
          )}
        </aside>
      )}

      {/* 7. RELATIONSHIP INSPECTOR CARD (AC-009) */}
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
            <span className="font-mono text-[10px] px-2 py-0.5 bg-[#18181B] border border-[#27272A] text-[#10B981] rounded-md font-medium uppercase tracking-wider">
              {selectedEdge.relation_type}
            </span>
            <span className="font-mono text-[10px] text-[#A1A1AA]">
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
