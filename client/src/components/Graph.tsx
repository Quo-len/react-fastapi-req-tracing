import React, { useCallback, useEffect, useState } from "react";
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
  Position,
  type Connection,
  addEdge as rfAddEdge,
  MarkerType,
  SelectionMode,
  ConnectionMode,
  Handle,
  getBezierPath,
  useStore,
  type EdgeProps,
  EdgeLabelRenderer,
} from "reactflow";
import dagre from "dagre";
import * as d3 from "d3-force";
import "reactflow/dist/style.css";
import { Layout, Cpu, Maximize, MousePointer2, X } from "lucide-react";

const nodeWidth = 200;
const nodeHeight = 80;

interface GraphProps {
  nodes: Node[];
  edges: Edge[];
  onConnect?: (connection: Connection) => void;
  onEdgeDelete?: (edgeId: string) => void;
}

// --- Smart Edge Utilities ---

function getHandleCoords(node: any, position: Position) {
  const { x, y, width, height } = node;
  switch (position) {
    case Position.Top:
      return { x: x + width / 2, y };
    case Position.Bottom:
      return { x: x + width / 2, y: y + height };
    case Position.Left:
      return { x, y: y + height / 2 };
    case Position.Right:
      return { x: x + width, y: y + height / 2 };
  }
}

function getBestHandlePair(source: any, target: any) {
  const positions = [Position.Top, Position.Bottom, Position.Left, Position.Right];
  let minDistance = Infinity;
  let bestPair = {
    sourcePos: Position.Bottom,
    targetPos: Position.Top,
    sx: 0,
    sy: 0,
    tx: 0,
    ty: 0,
  };

  const s = { ...source.positionAbsolute, ...source };
  const t = { ...target.positionAbsolute, ...target };

  positions.forEach((sp) => {
    const sc = getHandleCoords(s, sp);
    positions.forEach((tp) => {
      const tc = getHandleCoords(t, tp);
      const dist = Math.sqrt(Math.pow(sc.x - tc.x, 2) + Math.pow(sc.y - tc.y, 2));
      if (dist < minDistance) {
        minDistance = dist;
        bestPair = {
          sourcePos: sp,
          targetPos: tp,
          sx: sc.x,
          sy: sc.y,
          tx: tc.x,
          ty: tc.y,
        };
      }
    });
  });

  return bestPair;
}

// --- Custom Components ---

const SmartEdge = ({ id, source, target, markerEnd, style, data }: EdgeProps) => {
  const sourceNode = useStore(useCallback((store) => store.nodeInternals.get(source), [source]));
  const targetNode = useStore(useCallback((store) => store.nodeInternals.get(target), [target]));
  const { onEdgeDelete } = data || {};

  if (!sourceNode || !targetNode) {
    return null;
  }

  const { sx, sy, tx, ty, sourcePos, targetPos } = getBestHandlePair(sourceNode, targetNode);

  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX: sx,
    sourceY: sy,
    sourcePosition: sourcePos,
    targetX: tx,
    targetY: ty,
    targetPosition: targetPos,
  });

  return (
    <>
      <path
        id={id}
        className="react-flow__edge-path"
        d={edgePath}
        markerEnd={markerEnd}
        style={style}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            pointerEvents: 'all',
          }}
          className="nodrag nopan"
        >
          <button
            className="w-5 h-5 bg-white border border-gray-200 rounded-full flex items-center justify-center text-red-500 shadow-sm hover:bg-red-50 hover:border-red-200 transition-all cursor-pointer group"
            onClick={(event) => {
              event.stopPropagation();
              if (window.confirm('Видалити цей зв’язок?')) {
                onEdgeDelete?.(id);
              }
            }}
            title="Видалити зв’язок"
          >
            <X size={10} strokeWidth={3} className="group-hover:scale-110 transition-transform" />
          </button>
        </div>
      </EdgeLabelRenderer>
    </>
  );
};

const TraceableNode = ({ data }: any) => {
  const handleStyle = "w-1.5 h-1.5 !bg-blue-300 border-none hover:!bg-blue-500 transition-colors";
  
  return (
    <div className="bg-white border border-gray-300 rounded px-3 py-1.5 min-w-[120px] text-center shadow-sm">
      <Handle type="source" position={Position.Top} className={handleStyle} />
      <Handle type="target" position={Position.Top} className={handleStyle} />
      <Handle type="source" position={Position.Bottom} className={handleStyle} />
      <Handle type="target" position={Position.Bottom} className={handleStyle} />
      <Handle type="source" position={Position.Left} className={handleStyle} />
      <Handle type="target" position={Position.Left} className={handleStyle} />
      <Handle type="source" position={Position.Right} className={handleStyle} />
      <Handle type="target" position={Position.Right} className={handleStyle} />
      
      <div className="text-[11px] font-bold text-gray-700 truncate">{data.label}</div>
    </div>
  );
};

const nodeTypes = { traceable: TraceableNode };
const edgeTypes = { smart: SmartEdge };

// --- Layout Utilities ---

const getDagreLayout = (nodes: Node[], edges: Edge[], direction = "TB") => {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  dagreGraph.setGraph({ rankdir: direction, nodesep: 70, ranksep: 100 });

  nodes.forEach((node) => {
    const width = node.width || nodeWidth;
    const height = node.height || nodeHeight;
    dagreGraph.setNode(node.id, { width, height });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map((node) => {
    const nodeWithPosition = dagreGraph.node(node.id);
    const width = node.width || nodeWidth;
    const height = node.height || nodeHeight;

    node.position = {
      x: nodeWithPosition.x - width / 2,
      y: nodeWithPosition.y - height / 2,
    };

    return node;
  });

  return { nodes: layoutedNodes, edges };
};

const getForceLayout = (nodes: Node[], edges: Edge[]) => {
  const simulation = d3
    .forceSimulation(nodes as any)
    .force(
      "link",
      d3
        .forceLink(edges)
        .id((d: any) => d.id)
        .distance(220),
    )
    .force("charge", d3.forceManyBody().strength(-600))
    .force("center", d3.forceCenter(400, 300))
    .force("collide", d3.forceCollide().radius(130))
    .stop();

  for (let i = 0; i < 300; ++i) simulation.tick();

  const layoutedNodes = nodes.map((node: any) => {
    node.position = { x: node.x, y: node.y };
    return node;
  });

  return { nodes: layoutedNodes, edges };
};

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

  useEffect(() => {
    if (initialNodes.length > 0) {
      const formattedNodes = initialNodes.map((n) => ({
        ...n,
        type: 'traceable',
        style: { ...n.style, opacity: isInitialized ? 1 : 0 }
      }));
      
      const formattedEdges = initialEdges.map((e) => ({
        ...e,
        type: 'smart',
        data: { onEdgeDelete },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#3b82f6" },
        style: { stroke: "#3b82f6" },
      }));

      const currentIds = nodes.map(n => n.id).sort().join(',');
      const initialIds = initialNodes.map(n => n.id).sort().join(',');

      if (currentIds !== initialIds) {
        setNodes(formattedNodes.map(n => ({ ...n, style: { ...n.style, opacity: 0 } })));
        setIsInitialized(false);
      } else {
        setNodes((nds) => nds.map(nd => {
          const init = formattedNodes.find(inf => inf.id === nd.id);
          return init ? { ...nd, data: init.data } : nd;
        }));
      }
      setEdges(formattedEdges);
    }
  }, [initialNodes, initialEdges, onEdgeDelete]);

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
      // Prevent duplication check
      const alreadyExists = edges.some(e => 
        (e.source === params.source && e.target === params.target) ||
        (e.source === params.target && e.target === params.source)
      );

      if (alreadyExists) {
        return;
      }

      if (parentOnConnect) {
        parentOnConnect(params);
      }
      setEdges((eds) =>
        rfAddEdge(
          {
            ...params,
            type: 'smart',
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
