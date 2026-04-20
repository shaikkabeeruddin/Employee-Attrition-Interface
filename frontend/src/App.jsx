import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import KpiCard from "./components/KpiCard.jsx";
import RiskBar from "./components/RiskBar.jsx";

const API_BASE = "http://localhost:8000";

function useFetch(url) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    fetch(url)
      .then((res) => res.json())
      .then((json) => {
        setData(json);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError(err);
        setLoading(false);
      });
  }, [url]);

  return { data, loading, error };
}

function App() {
  const summary = useFetch(`${API_BASE}/metrics/summary`);
  const riskDist = useFetch(`${API_BASE}/metrics/risk-distribution`);
  const topHigh = useFetch(`${API_BASE}/metrics/top-high-risk?limit=20`);
  const featImp = useFetch(`${API_BASE}/metrics/feature-importance`);
  const riskDept = useFetch(`${API_BASE}/metrics/risk-by-department`);
  const riskRole = useFetch(`${API_BASE}/metrics/risk-by-jobrole?limit=10`);

  if (summary.loading && !summary.data) {
    return <div className="loading">Loading dashboard…</div>;
  }

  const s = summary.data;

  return (
    <div className="app">
      <header className="header">
        <h1>Employee Attrition Dashboard</h1>
        <p>Attrition analytics and ML risk scores.</p>
      </header>

      <section className="kpi-grid">
        <KpiCard label="Total Employees" value={s.total_employees} />
        <KpiCard label="Employees Left" value={s.left_employees} />
        <KpiCard label="Staying Employees" value={s.staying_employees} />
        <KpiCard label="Attrition Rate" value={s.attrition_rate} suffix="%" />
      </section>

      <section className="section">
        <h2>Risk Distribution</h2>
        {riskDist.loading ? (
          <p>Loading risk distribution…</p>
        ) : (
          <>
            <RiskBar data={riskDist.data} />
            <ul className="risk-list">
              {riskDist.data.map((d) => (
                <li key={d.risk_level}>
                  <strong>{d.risk_level}</strong>: {d.count} employees (
                  {d.percentage}%)
                </li>
              ))}
            </ul>
          </>
        )}
      </section>

      <section className="section">
        <h2>Top Features Influencing Attrition</h2>
        {featImp.loading ? (
          <p>Loading feature importance…</p>
        ) : (
          <div className="chart-card">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart
                data={featImp.data}
                layout="vertical"
                margin={{ left: 80, right: 20, top: 20, bottom: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis dataKey="feature" type="category" width={150} />
                <Tooltip />
                <Bar dataKey="importance" fill="#3498db" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>

      <section className="section grid-2">
        <div className="chart-card">
          <h2>Risk by Department</h2>
          {riskDept.loading ? (
            <p>Loading…</p>
          ) : (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={riskDept.data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="Department" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avg_risk" fill="#9b59b6" name="Avg Risk" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-card">
          <h2>Top Job Roles by Risk</h2>
          {riskRole.loading ? (
            <p>Loading…</p>
          ) : (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={riskRole.data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="JobRole" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avg_risk" fill="#e67e22" name="Avg Risk" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </section>

      <section className="section">
        <h2>Top High‑Risk Employees</h2>
        {topHigh.loading ? (
          <p>Loading…</p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Emp #</th>
                  <th>Age</th>
                  <th>Dept</th>
                  <th>Job Role</th>
                  <th>Monthly Income</th>
                  <th>Years at Company</th>
                  <th>Risk Score</th>
                  <th>Risk Level</th>
                </tr>
              </thead>
              <tbody>
                {topHigh.data.map((e) => (
                  <tr key={e.EmployeeNumber}>
                    <td>{e.EmployeeNumber}</td>
                    <td>{e.Age}</td>
                    <td>{e.Department}</td>
                    <td>{e.JobRole}</td>
                    <td>{e.MonthlyIncome}</td>
                    <td>{e.YearsAtCompany}</td>
                    <td>{e.AttritionRiskScore.toFixed(3)}</td>
                    <td>{e.RiskLevel}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default App;