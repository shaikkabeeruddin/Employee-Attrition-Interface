export default function RiskBar({ data }) {
  if (!data || data.length === 0) return null;

  const total = data.reduce((s, d) => s + d.count, 0);
  const colors = {
    HIGH: "#e74c3c",
    MEDIUM: "#f39c12",
    LOW: "#2ecc71",
  };

  return (
    <div className="risk-bar">
      {data.map((d) => {
        const width = total ? (d.count / total) * 100 : 0;
        return (
          <div
            key={d.risk_level}
            className="risk-bar-segment"
            style={{
              width: `${width}%`,
              backgroundColor: colors[d.risk_level] || "#3498db",
            }}
            title={`${d.risk_level}: ${d.count} (${d.percentage}%)`}
          >
            <span>{d.risk_level}</span>
          </div>
        );
      })}
    </div>
  );
}