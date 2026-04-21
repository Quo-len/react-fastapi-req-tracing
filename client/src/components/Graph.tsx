import React, { useCallback, useEffect, useState, useMemo } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  useReactFlow,
  ReactFlowProvider,
  Panel,
  type Node,
  type Edge,
  type Connection,
  addEdge as rfAddEdge,
  MarkerType,
  SelectionMode,
  ConnectionMode,
} from "reactflow";
import "reactflow/dist/style.css";
import { Layout, Cpu, Maximize, MousePointer2 } from "lucide-react";

import TraceableNode from "./graph/TraceableNode";
import SmartEdge from "./graph/SmartEdge";
import { getDagreLayout, getForceLayout } from "./graph/layoutUtils";

interface GraphProps {
  nodes: Node[];
  edges: Edge[];
  onConnect?: (connection: Connection) => void;
  onEdgeDelete?: (edgeId: string) => void;
}

const Flow: React.FC<GraphProps> = ({
  nodes: initialNodes,
  edges: initialEdges,
  onConnect: parentOnConnect,
  onEdgeDelete,
}) => {
  const { fitView } = useReactFlow();
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [isInitialized, setIsInitialized] = useState(false);
  const [hoveredNodeText, setHoveredNodeText] = useState<string | null>(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  // Memoize nodeTypes and edgeTypes to prevent React Flow warnings
  const nodeTypes = useMemo(() => ({ traceable: TraceableNode }), []);
  const edgeTypes = useMemo(() => ({ smart: SmartEdge }), []);

  // Update nodes and edges when initial props change
  useEffect(() => {
    if (initialNodes.length > 0) {
      const formattedNodes = initialNodes.map((n) => ({
        ...n,
        type: "traceable",
        style: { ...n.style, opacity: isInitialized ? 1 : 0 },
      }));

      const formattedEdges = initialEdges.map((e) => ({
        ...e,
        type: "smart",
        data: { onEdgeDelete },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#3b82f6" },
        style: { stroke: "#3b82f6" },
      }));

      const currentIds = nodes
        .map((n) => n.id)
        .sort()
        .join(",");
      const initialIds = initialNodes
        .map((n) => n.id)
        .sort()
        .join(",");

      if (currentIds !== initialIds) {
        setNodes(
          formattedNodes.map((n) => ({
            ...n,
            style: { ...n.style, opacity: 0 },
          })),
        );
        setIsInitialized(false);
      } else {
        setNodes((nds) =>
          nds.map((nd) => {
            const init = formattedNodes.find((inf) => inf.id === nd.id);
            return init ? { ...nd, data: init.data } : nd;
          }),
        );
      }
      setEdges(formattedEdges);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialNodes, initialEdges, onEdgeDelete, isInitialized]);

  // Handle automatic layout after nodes are measured
  useEffect(() => {
    const allMeasured =
      nodes.length > 0 && nodes.every((n) => n.width && n.height);
    if (allMeasured && !isInitialized) {
      const { nodes: layoutedNodes, edges: layoutedEdges } = getDagreLayout(
        nodes.map((n) => ({ ...n, style: { ...n.style, opacity: 1 } })),
        edges,
      );
      setNodes(layoutedNodes);
      setEdges(layoutedEdges);
      setIsInitialized(true);
      setTimeout(() => fitView({ duration: 800 }), 100);
    }
  }, [nodes, edges, isInitialized, setNodes, setEdges, fitView]);

  const onLayout = useCallback(
    (type: "TB" | "LR" | "FORCE") => {
      let layouted;
      if (type === "FORCE") {
        layouted = getForceLayout([...nodes], [...edges]);
      } else {
        layouted = getDagreLayout([...nodes], [...edges], type);
      }
      setNodes([...layouted.nodes]);
      setEdges([...layouted.edges]);
      setTimeout(() => fitView({ duration: 800 }), 50);
    },
    [nodes, edges, setNodes, setEdges, fitView],
  );

  const onConnect = useCallback(
    (params: Connection) => {
      const alreadyExists = edges.some(
        (e) =>
          (e.source === params.source && e.target === params.target) ||
          (e.source === params.target && e.target === params.source),
      );

      if (alreadyExists) return;

      if (parentOnConnect) parentOnConnect(params);

      setEdges((eds) =>
        rfAddEdge(
          {
            ...params,
            type: "smart",
            data: { onEdgeDelete },
            animated: true,
            markerEnd: { type: MarkerType.ArrowClosed, color: "#3b82f6" },
            style: { stroke: "#3b82f6" },
          },
          eds,
        ),
      );
    },
    [setEdges, parentOnConnect, onEdgeDelete, edges],
  );

  const onNodeMouseEnter = useCallback(
    (event: React.MouseEvent, node: Node) => {
      setHoveredNodeText(node.data.fullText || node.data.label);
      setTooltipPos({ x: event.clientX, y: event.clientY });
    },
    [],
  );

  const onNodeMouseMove = useCallback((event: React.MouseEvent) => {
    setTooltipPos({ x: event.clientX, y: event.clientY });
  }, []);

  const onNodeMouseLeave = useCallback(() => {
    setHoveredNodeText(null);
  }, []);

  return (
    <>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onNodeMouseEnter={onNodeMouseEnter}
        onNodeMouseMove={onNodeMouseMove}
        onNodeMouseLeave={onNodeMouseLeave}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        className="bg-gray-50"
        proOptions={{ hideAttribution: true }}
        minZoom={0.2}
        maxZoom={1.7}
        snapGrid={[10, 10]}
        snapToGrid={true}
        selectionOnDrag
        selectionMode={SelectionMode.Partial}
        connectionMode={ConnectionMode.Loose}
      >
        <Background />
        <Controls />
        <MiniMap />
        <Panel
          position="top-right"
          className="flex flex-wrap gap-2 bg-white/80 p-2 rounded-lg shadow-sm border border-gray-200 backdrop-blur-sm"
        >
          <button
            onClick={() => onLayout("TB")}
            className="bg-white p-2 rounded border border-gray-200 shadow-sm hover:bg-gray-100 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Layout size={12} className="rotate-180" /> Вертикально
          </button>
          <button
            onClick={() => onLayout("LR")}
            className="bg-white p-2 rounded border border-gray-200 shadow-sm hover:bg-gray-100 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Layout size={12} className="-rotate-90" /> Горизонтально
          </button>
          <button
            onClick={() => onLayout("FORCE")}
            className="bg-blue-600 text-white p-2 rounded border border-blue-700 shadow-sm hover:bg-blue-700 flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Cpu size={12} /> Збалансовано
          </button>
          <button
            onClick={() => fitView({ duration: 800 })}
            className="bg-gray-800 text-white p-2 rounded border border-gray-900 shadow-sm hover:bg-black flex items-center gap-1 text-[10px] font-bold uppercase tracking-tight transition-all"
          >
            <Maximize size={12} /> Центрувати
          </button>
        </Panel>
      </ReactFlow>

      {hoveredNodeText && (
        <div
          className="fixed z-[100] bg-gray-900 text-white p-3 rounded-lg shadow-xl max-w-xs text-xs pointer-events-none animate-in fade-in zoom-in duration-150 border border-gray-700"
          style={{
            left: tooltipPos.x + 15,
            top: tooltipPos.y + 15,
          }}
        >
          <div className="font-bold text-blue-400 mb-1 flex items-center gap-1">
            <MousePointer2 size={10} /> Зміст вимоги:
          </div>
          {hoveredNodeText}
        </div>
      )}
    </>
  );
};

const Graph: React.FC<GraphProps> = (props) => {
  return (
    <div
      style={{
        width: "100%",
        height: "600px",
        border: "1px solid #e5e7eb",
        borderRadius: "12px",
        overflow: "hidden",
        boxShadow: "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
      }}
    >
      <ReactFlowProvider>
        <Flow {...props} />
      </ReactFlowProvider>
    </div>
  );
};

export default Graph;
