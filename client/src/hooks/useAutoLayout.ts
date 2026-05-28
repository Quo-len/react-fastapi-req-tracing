import { useCallback } from "react";
import {
  useReactFlow,
  ReactFlowNodesValidator,
  Node,
  Edge,
  Position,
} from "reactflow";
import dagre from "dagre";

const dagreGraph = new dagre.graphlib.Graph();
dagreGraph.setDefaultEdgeLabel(() => ({}));

const nodeWidth = 172;
const nodeHeight = 36;

export const useAutoLayout = () => {
  const { setNodes, setEdges, fitView } = useReactFlow();

  const onLayout = useCallback(
    (direction = "TB") => {
      const { nodes, edges } = getNodesAndEdges();

      dagreGraph.setGraph({ rankdir: direction });

      nodes.forEach((node) => {
        dagreGraph.setNode(node.id, { width: nodeWidth, height: nodeHeight });
      });

      edges.forEach((edge) => {
        dagreGraph.setEdge(edge.source, edge.target);
      });

      dagre.layout(dagreGraph);

      const newNodes = nodes.map((node) => {
        const nodeWithPosition = dagreGraph.node(node.id);
        node.targetPosition = direction === "LR" ? Position.Left : Position.Top;
        node.sourcePosition =
          direction === "LR" ? Position.Right : Position.Bottom;

        // We are shifting the dagre node position (which is center-based)
        // to the top left position (which React Flow uses)
        node.position = {
          x: nodeWithPosition.x - nodeWidth / 2,
          y: nodeWithPosition.y - nodeHeight / 2,
        };

        return node;
      });

      setNodes(newNodes);
      setEdges(edges);

      setTimeout(() => fitView({ duration: 800 }), 0);
    },
    [setNodes, setEdges, fitView],
  );

  const getNodesAndEdges = () => {
    // This is a helper to get current state if needed,
    // but usually we pass them as arguments or use the hook's internal state access
    // For simplicity, we'll expect nodes/edges to be passed to onLayout if not using internal store
    return { nodes: [] as Node[], edges: [] as Edge[] };
  };

  return { onLayout };
};
