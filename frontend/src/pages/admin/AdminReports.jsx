
import { useEffect, useMemo, useState } from "react";
import {
  FileText,
  GraduationCap,
  Users,
  CheckCircle,
  Clock,
  Download,
  TrendingUp,
  BarChart3,
  RefreshCw,
} from "lucide-react";

import api from "../../api/axios";
import "./AdminReports.css";

const REPORT_ICONS = {
  students: Users,
  scholarships: GraduationCap,
  verifications: CheckCircle,
  recommendations: TrendingUp,
  imports: FileText,
  reminders: Clock,
};

const COLORS = [
  "#3978d5",
  "#20a58b",
  "#f2a93b",
  "#e46b72",
  "#8b72d6",
  "#36a6c8",
  "#8796a8",
];

function getErrorMessage(error) {
  const data = error?.response?.data;

  if (typeof data === "string") return data;
  if (data?.detail) return data.detail;
  if (data?.message) return data.message;

  if (data && typeof data === "object") {
    return Object.values(data).flat().filter(Boolean).join(" ");
  }

  return error?.message || "Something went wrong. Please try again.";
}

function formatDate(value) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getColumnKey(column) {
  if (typeof column === "string") return column;
  return column?.key || column?.field || column?.name || "";
}

function getColumnLabel(column) {
  if (typeof column === "string") {
    return column.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
  }

  return (
    column?.label ||
    column?.title ||
    getColumnKey(column).replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase())
  );
}

function DoughnutChart({ title, data }) {
  const validData = data.filter(
    (item) => Number.isFinite(Number(item.count)) && Number(item.count) > 0
  );

  const total = validData.reduce(
    (sum, item) => sum + Number(item.count),
    0
  );

  let currentAngle = 0;

  const segments = validData.map((item, index) => {
    const value = Number(item.count);
    const angle = (value / total) * 360;
    const startAngle = currentAngle;

    currentAngle += angle;

    return {
      ...item,
      color: COLORS[index % COLORS.length],
      startAngle,
      angle,
    };
  });

  const polarPoint = (angle) => {
    const radians = ((angle - 90) * Math.PI) / 180;

    return {
      x: 100 + 75 * Math.cos(radians),
      y: 100 + 75 * Math.sin(radians),
    };
  };

  const paths = segments.map((segment) => {
    const start = polarPoint(segment.startAngle);
    const end = polarPoint(segment.startAngle + segment.angle);
    const largeArc = segment.angle > 180 ? 1 : 0;

    return {
      ...segment,
      path:
        `M 100 100 L ${start.x} ${start.y} ` +
        `A 75 75 0 ${largeArc} 1 ${end.x} ${end.y} Z`,
    };
  });

  return (
    <div className="reports-chart-card">
      <h3>{title}</h3>

      {total > 0 ? (
        <>
          <div className="reports-doughnut-layout">
            <div className="reports-doughnut">
              <svg viewBox="0 0 200 200" role="img" aria-label={title}>
                {paths.map((segment, index) => (
                  <path
                    key={`${segment.metric}-${index}`}
                    d={segment.path}
                    fill={segment.color}
                  >
                    <title>{`${segment.metric}: ${segment.count}`}</title>
                  </path>
                ))}
                <circle cx="100" cy="100" r="49" fill="white" />
                <text
                  x="100"
                  y="95"
                  textAnchor="middle"
                  className="reports-doughnut-total"
                >
                  {total}
                </text>
                <text
                  x="100"
                  y="114"
                  textAnchor="middle"
                  className="reports-doughnut-label"
                >
                  Total
                </text>
              </svg>
            </div>

            <div className="reports-chart-legend">
              {segments.map((item, index) => (
                <div key={`${item.metric}-${index}`}>
                  <span
                    className="reports-legend-dot"
                    style={{ backgroundColor: item.color }}
                  />
                  <span>{item.metric}</span>
                  <strong>{item.count}</strong>
                </div>
              ))}
            </div>
          </div>
        </>
      ) : (
        <div className="reports-chart-empty">
          No positive values available for this chart.
        </div>
      )}
    </div>
  );
}

function BarChart({ title, data }) {
  const validData = data.filter(
    (item) => Number.isFinite(Number(item.count))
  );

  const maxValue = Math.max(
    1,
    ...validData.map((item) => Number(item.count))
  );

  return (
    <div className="reports-chart-card">
      <h3>{title}</h3>

      {validData.length > 0 ? (
        <div className="reports-bar-chart">
          {validData.map((item, index) => {
            const value = Number(item.count);
            const width = (value / maxValue) * 100;

            return (
              <div
                className="reports-bar-row"
                key={`${item.metric}-${index}`}
              >
                <div className="reports-bar-label">
                  <span>{item.metric}</span>
                  <strong>{value}</strong>
                </div>

                <div className="reports-bar-track">
                  <div
                    className="reports-bar-fill"
                    style={{
                      width: `${width}%`,
                      backgroundColor: COLORS[index % COLORS.length],
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="reports-chart-empty">
          No chart data available.
        </div>
      )}
    </div>
  );
}

function getCharts(rows) {
  const groups = {};

  rows.forEach((row) => {
    if (
      !row.section ||
      row.metric === undefined ||
      row.count === undefined
    ) {
      return;
    }

    if (!groups[row.section]) {
      groups[row.section] = [];
    }

    groups[row.section].push(row);
  });

  return Object.entries(groups)
    .filter(([section, items]) => {
      return (
        section !== "Summary" &&
        items.some((item) => Number.isFinite(Number(item.count)))
      );
    })
    .map(([section, items]) => ({
      title: section,
      data: items,
    }));
}

function AdminReports() {
  const [reports, setReports] = useState([]);
  const [selectedType, setSelectedType] = useState("");
  const [reportData, setReportData] = useState(null);

  const [catalogLoading, setCatalogLoading] = useState(true);
  const [reportLoading, setReportLoading] = useState(false);
  const [downloadLoading, setDownloadLoading] = useState("");

  const [error, setError] = useState("");
  const [downloadError, setDownloadError] = useState("");

  const fetchReports = async () => {
    try {
      setCatalogLoading(true);
      setError("");

      const response = await api.get("admin/reports/");
      const records = response.data?.reports;

      if (!Array.isArray(records)) {
        throw new Error("Invalid report catalog received from the server.");
      }

      setReports(records);

      if (records.length > 0) {
        setSelectedType((current) => {
          const exists = records.some(
            (item) => item.report_type === current
          );

          return exists ? current : records[0].report_type;
        });
      } else {
        setSelectedType("");
        setReportData(null);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setCatalogLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  useEffect(() => {
    if (!selectedType) {
      setReportData(null);
      return;
    }

    let cancelled = false;

    const fetchReport = async () => {
      try {
        setReportLoading(true);
        setError("");
        setReportData(null);

        const response = await api.get(
          `admin/reports/${selectedType}/`
        );

        if (!cancelled) {
          setReportData(response.data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(getErrorMessage(err));
        }
      } finally {
        if (!cancelled) {
          setReportLoading(false);
        }
      }
    };

    fetchReport();

    return () => {
      cancelled = true;
    };
  }, [selectedType]);

  const selectedReport = reports.find(
    (item) => item.report_type === selectedType
  );

  const rows = Array.isArray(reportData?.rows)
    ? reportData.rows
    : [];

  const columns = useMemo(() => {
    if (Array.isArray(reportData?.columns)) {
      return reportData.columns;
    }

    if (rows.length > 0) {
      return Object.keys(rows[0]);
    }

    return [];
  }, [reportData, rows]);

  const summaryCards = useMemo(
    () =>
      rows.filter(
        (item) =>
          item.section === "Summary" &&
          item.metric !== undefined &&
          item.count !== undefined
      ),
    [rows]
  );

  const charts = useMemo(() => getCharts(rows), [rows]);

  const downloadReport = async (format) => {
    if (!selectedType) return;

    try {
      setDownloadLoading(format);
      setDownloadError("");

      const response = await api.get(
        `admin/reports/${selectedType}/${format}/`,
        { responseType: "blob" }
      );

      const blob = new Blob([response.data], {
        type:
          format === "pdf"
            ? "application/pdf"
            : "text/csv;charset=utf-8;",
      });

      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      const contentDisposition =
        response.headers?.["content-disposition"];

      const filenameMatch = contentDisposition?.match(
        /filename="?([^"]+)"?/i
      );

      const filename =
        filenameMatch?.[1] ||
        `scholarspot-${selectedType}-report.${format}`;

      link.href = url;
      link.download = filename;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);
    } catch (err) {
      setDownloadError(getErrorMessage(err));
    } finally {
      setDownloadLoading("");
    }
  };

  const SelectedIcon = REPORT_ICONS[selectedType] || BarChart3;

  return (
    <div className="admin-reports-page">
      <div className="admin-reports-heading">
        <div>
          <h1>Reports & Analytics</h1>
          <p>
            Explore ScholarSpot platform statistics through visual analytics.
          </p>
        </div>

        <button
          className="reports-refresh-btn"
          onClick={fetchReports}
          disabled={catalogLoading}
        >
          <RefreshCw size={17} />
          {catalogLoading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {catalogLoading && (
        <div className="reports-card">
          <p>Loading available reports...</p>
        </div>
      )}

      {error && (
        <div className="reports-card reports-error">
          <p>{error}</p>
          <button onClick={fetchReports}>Try Again</button>
        </div>
      )}

      {!catalogLoading && !error && (
        <>
          <section className="reports-card">
            <div className="reports-card-heading">
              <div>
                <h2>Select Report</h2>
                <p>Choose the platform section you want to analyse.</p>
              </div>
              <BarChart3 size={21} />
            </div>

            <div className="reports-selector-grid">
              {reports.map((report) => {
                const Icon =
                  REPORT_ICONS[report.report_type] || FileText;

                return (
                  <button
                    type="button"
                    key={report.report_type}
                    className={`reports-selector ${
                      selectedType === report.report_type ? "active" : ""
                    }`}
                    onClick={() => setSelectedType(report.report_type)}
                  >
                    <Icon size={20} />
                    <span>{report.title}</span>
                  </button>
                );
              })}
            </div>
          </section>

          {selectedType && (
            <>
              <section className="reports-card reports-selected-card">
                <div className="reports-card-heading">
                  <div>
                    <h2>
                      {reportData?.report_title ||
                        selectedReport?.title ||
                        "Selected Report"}
                    </h2>

                    <p>
                      {reportData?.generated_at
                        ? `Generated: ${formatDate(reportData.generated_at)}`
                        : "Current aggregate platform statistics"}
                    </p>
                  </div>

                  <SelectedIcon size={23} />
                </div>

                {reportLoading ? (
                  <div className="reports-loading">
                    <RefreshCw size={20} />
                    Loading report data...
                  </div>
                ) : (
                  <>
                    {summaryCards.length > 0 && (
                      <div className="reports-stats-grid">
                        {summaryCards.map((item, index) => (
                          <div
                            className="reports-stat-card"
                            key={`${item.metric}-${index}`}
                          >
                            <div className="reports-stat-icon blue">
                              <BarChart3 size={21} />
                            </div>

                            <div>
                              <p>{item.metric}</p>
                              <h2>{item.count}</h2>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {charts.length > 0 && (
                      <section className="reports-analytics-section">
                        <div className="reports-analytics-heading">
                          <div>
                            <h2>Visual Analytics</h2>
                            <p>
                              Charts generated from the selected report's
                              actual backend data.
                            </p>
                          </div>
                          <TrendingUp size={22} />
                        </div>

                        <div className="reports-charts-grid">
                          {charts.map((chart, index) => {
                            const numericValues = chart.data.every(
                              (item) =>
                                Number.isFinite(Number(item.metric))
                            );

                            const useBarChart =
                              chart.data.length > 5 ||
                              numericValues ||
                              chart.title === "Source" ||
                              chart.title === "Course" ||
                              chart.title === "Category" ||
                              chart.title === "Domicile state" ||
                              chart.title === "Days before deadline";

                            return useBarChart ? (
                              <BarChart
                                key={`${chart.title}-${index}`}
                                title={chart.title}
                                data={chart.data}
                              />
                            ) : (
                              <DoughnutChart
                                key={`${chart.title}-${index}`}
                                title={chart.title}
                                data={chart.data}
                              />
                            );
                          })}
                        </div>
                      </section>
                    )}

                    {rows.length > 0 && columns.length > 0 ? (
                      <section className="reports-data-section">
                        <div className="reports-analytics-heading">
                          <div>
                            <h2>Detailed Report Data</h2>
                            <p>
                              Complete records received from the backend.
                            </p>
                          </div>
                          <FileText size={21} />
                        </div>

                        <div className="reports-table-wrapper">
                          <table className="reports-table">
                            <thead>
                              <tr>
                                {columns.map((column, index) => (
                                  <th key={`${getColumnKey(column)}-${index}`}>
                                    {getColumnLabel(column)}
                                  </th>
                                ))}
                              </tr>
                            </thead>

                            <tbody>
                              {rows.map((row, rowIndex) => (
                                <tr key={rowIndex}>
                                  {columns.map((column, columnIndex) => {
                                    const key = getColumnKey(column);

                                    return (
                                      <td key={`${key}-${columnIndex}`}>
                                        {row[key] === null ||
                                        row[key] === undefined
                                          ? "—"
                                          : String(row[key])}
                                      </td>
                                    );
                                  })}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </section>
                    ) : (
                      <div className="reports-empty">
                        No report records are available for this section.
                      </div>
                    )}
                  </>
                )}
              </section>

              <section className="reports-card reports-export-card">
                <div className="reports-card-heading">
                  <div>
                    <h2>Download Report</h2>
                    <p>Export the selected report using the backend.</p>
                  </div>
                  <Download size={21} />
                </div>

                <div className="reports-export-list">
                  <div>
                    <FileText size={20} />
                    <span>CSV Report</span>

                    <button
                      onClick={() => downloadReport("csv")}
                      disabled={Boolean(downloadLoading)}
                    >
                      <Download size={15} />
                      {downloadLoading === "csv"
                        ? "Downloading..."
                        : "Download CSV"}
                    </button>
                  </div>

                  <div>
                    <FileText size={20} />
                    <span>PDF Report</span>

                    <button
                      onClick={() => downloadReport("pdf")}
                      disabled={Boolean(downloadLoading)}
                    >
                      <Download size={15} />
                      {downloadLoading === "pdf"
                        ? "Downloading..."
                        : "Download PDF"}
                    </button>
                  </div>
                </div>

                {downloadError && (
                  <p className="reports-error">{downloadError}</p>
                )}
              </section>
            </>
          )}
        </>
      )}
    </div>
  );
}

export default AdminReports;
