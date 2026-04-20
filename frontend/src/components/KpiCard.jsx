export default function KpiCard({ label, value, suffix }) {
  return (
    <div className="kpi-card">
      <p className="kpi-label">{label}</p>
      <p className="kpi-value">
        {value}
        {suffix}
      </p>
    </div>
  );
}