type SummaryCardProps = {
  title: string;
  value: number;
  tone?: "default" | "profit";
};

function formatNumber(value: number): string {
  return value.toLocaleString("ko-KR");
}

export default function SummaryCard({ title, value, tone = "default" }: SummaryCardProps) {
  const valueClassName =
    tone === "profit" ? (value >= 0 ? "summary-card-value positive" : "summary-card-value negative") : "summary-card-value";

  return (
    <article className="summary-card">
      <p className="summary-card-title">{title}</p>
      <p className={valueClassName}>{formatNumber(value)}</p>
    </article>
  );
}
