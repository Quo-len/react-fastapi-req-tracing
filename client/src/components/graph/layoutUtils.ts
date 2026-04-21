import { type Node, type Edge } from "reactflow";
import dagre from "dagre";
import * as d3 from "d3-force";

const nodeWidth = 200;
const nodeHeight = 80;

export const getDagreLayout = (
  nodes: Node[],
  edges: Edge[],
  direction = "TB",
) => {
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

export const getForceLayout = (nodes: Node[], edges: Edge[]) => {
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
