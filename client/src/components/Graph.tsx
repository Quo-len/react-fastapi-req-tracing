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
  ConnectionMode,
  SelectionMode,
} from "reactflow";
import dagre from "dagre";
import * as d3 from "d3-force";
import "reactflow/dist/style.css";
import { Layout, Maximize, Cpu, RotateCcw } from "lucide-react";

const nodeWidth = 200;
const nodeHeight = 100;

interface GraphProps {
  nodes: Node[];
  edges: Edge[];
}

const getDagreLayout = (nodes: Node[], edges: Edge[], direction = "TB") => {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  const isHorizontal = direction === "LR";
  dagreGraph.setGraph({ rankdir: direction, nodesep: 70, ranksep: 100 });

  nodes.forEach((node) => {
    // Use measured dimensions if available, otherwise fallback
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

    node.targetPosition = isHorizontal ? Position.Left : Position.Top;
    node.sourcePosition = isHorizontal ? Position.Right : Position.Bottom;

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
        .distance(200),
    )
    .force("charge", d3.forceManyBody().strength(-500))
    .force("center", d3.forceCenter(400, 300))
    .force("collide", d3.forceCollide().radius(120))
    .stop();

  // Run simulation for a fixed number of ticks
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
}) => {
  const { fitView } = useReactFlow();
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [isInitialized, setIsInitialized] = useState(false);

  // Initial update and measurement pass
  useEffect(() => {
    if (initialNodes.length > 0) {
      setNodes(
        initialNodes.map((n) => ({ ...n, style: { ...n.style, opacity: 0 } })),
      );
      setEdges(initialEdges);
      setIsInitialized(false);
    }
  }, [initialNodes, initialEdges, setNodes, setEdges]);

  // Once nodes are measured by React Flow, apply layout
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

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      fitView
      className="bg-gray-50"
      proOptions={{ hideAttribution: true }}
      minZoom={0.2}
      maxZoom={1.7}
      snapGrid={[10, 10]}
      connectionMode={ConnectionMode.Loose}
      snapToGrid={true}
      selectionMode={SelectionMode.Partial}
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
