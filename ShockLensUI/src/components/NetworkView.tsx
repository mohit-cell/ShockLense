import { NetworkEdge, NetworkNode, Sector } from "../types/dashboard";
import Panel from "./Panel";

type NetworkViewProps = {
  selectedSector: Sector;
  nodes: NetworkNode[];
  edges: NetworkEdge[];
};

const NetworkView = ({ selectedSector, nodes, edges }: NetworkViewProps) => (
  <Panel
    eyebrow="Influence graph"
    title="Constellation network"
    subtitle="A dynamic view of sector, company, and macro relationships for a live demo moment."
    className="network-panel"
  >
    <div className="network-meta">
      <div>
        <span>Focus sector</span>
        <strong>{selectedSector.name}</strong>
      </div>
      <div>
        <span>Nodes</span>
        <strong>{nodes.length}</strong>
      </div>
      <div>
        <span>Edges above threshold</span>
        <strong>{edges.length}</strong>
      </div>
    </div>
    <svg viewBox="0 0 1000 620" className="network-svg" role="img" aria-label="Relationship network">
      <defs>
        <filter id="networkGlow">
          <feGaussianBlur stdDeviation="6" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {edges.map((edge) => {
        const source = nodes.find((node) => node.id === edge.source);
        const target = nodes.find((node) => node.id === edge.target);
        if (!source || !target) {
          return null;
        }
        const stroke = edge.sign === "positive" ? "rgba(83, 223, 255, 0.52)" : "rgba(255, 120, 172, 0.42)";
        return (
          <line
            key={`${edge.source}-${edge.target}`}
            x1={source.x * 10}
            y1={source.y * 6.2}
            x2={target.x * 10}
            y2={target.y * 6.2}
            stroke={stroke}
            strokeWidth={1.4 + edge.weight * 2.8}
            strokeLinecap="round"
            className="network-edge"
          />
        );
      })}

      {nodes.map((node) => {
        const radius = node.type === "company" ? 18 : node.type === "macro" ? 20 : 24;
        const fill =
          node.type === "sector"
            ? "rgba(118, 103, 255, 0.78)"
            : node.type === "macro"
              ? "rgba(255, 184, 73, 0.78)"
              : "rgba(86, 219, 255, 0.78)";
        return (
          <g
            key={node.id}
            className={`network-node network-node-${node.type}`}
            transform={`translate(${node.x * 10}, ${node.y * 6.2})`}
            filter="url(#networkGlow)"
          >
            <circle r={radius + node.strength * 0.08} fill={fill} opacity="0.14" />
            <circle r={radius} fill={fill} />
            <text y={5} textAnchor="middle">
              {node.label}
            </text>
          </g>
        );
      })}
    </svg>
  </Panel>
);

export default NetworkView;
