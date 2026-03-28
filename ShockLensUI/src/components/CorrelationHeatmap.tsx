import { HeatmapItem, Sector } from "../types/dashboard";
import Panel from "./Panel";

type CorrelationHeatmapProps = {
  selectedSector: Sector;
  items: HeatmapItem[];
  matrix: number[][];
};

const cellColor = (value: number) => {
  if (value >= 0) {
    return `rgba(87, 220, 255, ${0.16 + value * 0.48})`;
  }
  return `rgba(255, 120, 172, ${0.16 + Math.abs(value) * 0.42})`;
};

const CorrelationHeatmap = ({ selectedSector, items, matrix }: CorrelationHeatmapProps) => (
  <Panel
    eyebrow="Correlation"
    title="Signal alignment heatmap"
    subtitle={`Relationship intensity around ${selectedSector.name}, its leading companies, and the macro backdrop.`}
    className="heatmap-panel"
  >
    <div className="heatmap-legend">
      <span>Negative</span>
      <div className="heatmap-scale" />
      <span>Positive</span>
    </div>
    <div className="heatmap-wrapper">
      <div
        className="heatmap-grid"
        style={{ gridTemplateColumns: `160px repeat(${items.length}, minmax(62px, 1fr))` }}
      >
        <div className="heatmap-corner">Signal</div>
        {items.map((item) => (
          <div key={`column-${item.id}`} className="heatmap-axis heatmap-column">
            {item.label}
          </div>
        ))}

        {items.map((rowItem, rowIndex) => (
          <div key={rowItem.id} className="heatmap-row-group">
            <div className="heatmap-axis heatmap-row">{rowItem.label}</div>
            {items.map((columnItem, columnIndex) => {
              const value = matrix[rowIndex][columnIndex];
              return (
                <div
                  key={`${rowItem.id}-${columnItem.id}`}
                  className="heatmap-cell"
                  style={{ background: cellColor(value) }}
                  title={`${rowItem.label} vs ${columnItem.label}: ${value.toFixed(2)}`}
                >
                  {value.toFixed(2)}
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  </Panel>
);

export default CorrelationHeatmap;
