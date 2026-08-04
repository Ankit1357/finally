interface SparklineProps {
  data: number[];
  width?: number;
  height?: number;
  color?: string;
}

/**
 * Lightweight inline SVG sparkline. Data accumulates on the client from the SSE
 * stream, so early on the series is short and fills in progressively.
 */
export function Sparkline({ data, width = 64, height = 20, color = '#8b949e' }: SparklineProps) {
  if (data.length < 2) {
    return (
      <svg width={width} height={height} aria-hidden="true">
        <line
          x1={0}
          y1={height / 2}
          x2={width}
          y2={height / 2}
          stroke="#30363d"
          strokeDasharray="2 2"
        />
      </svg>
    );
  }

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;
  const stepX = width / (data.length - 1);

  const points = data
    .map((v, i) => {
      const x = i * stepX;
      // Pad 1px top/bottom so extremes aren't clipped.
      const y = height - 1 - ((v - min) / range) * (height - 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');

  // Direction over the full window tints the line up/down.
  const trend = data[data.length - 1] - data[0];
  const stroke = trend > 0 ? '#3fb950' : trend < 0 ? '#f85149' : color;

  return (
    <svg width={width} height={height} aria-hidden="true" className="overflow-visible">
      <polyline
        points={points}
        fill="none"
        stroke={stroke}
        strokeWidth={1.25}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
}
