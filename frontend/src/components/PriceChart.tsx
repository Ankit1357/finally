'use client';

import { useEffect, useRef } from 'react';
import {
  createChart,
  ColorType,
  type IChartApi,
  type ISeriesApi,
  type LineData,
  type UTCTimestamp,
} from 'lightweight-charts';
import type { TickerState } from '@/lib/usePriceStream';

interface PriceChartProps {
  ticker: string | null;
  live: TickerState | undefined;
}

/**
 * Detailed line chart for the selected ticker. The series is built from the
 * client-accumulated spark points (since page load), then extended live as new
 * ticks arrive. Switching tickers reseeds the whole series.
 */
export function PriceChart({ ticker, live }: PriceChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Area'> | null>(null);
  const lastTickerRef = useRef<string | null>(null);
  const lastLenRef = useRef(0);

  // Create the chart once.
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#8b949e',
        fontFamily: 'var(--font-mono), monospace',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: 'rgba(48,54,61,0.4)' },
        horzLines: { color: 'rgba(48,54,61,0.4)' },
      },
      rightPriceScale: { borderColor: '#30363d' },
      timeScale: { borderColor: '#30363d', timeVisible: true, secondsVisible: true },
      crosshair: { horzLine: { color: '#ecad0a' }, vertLine: { color: '#ecad0a' } },
      handleScroll: false,
      handleScale: false,
    });

    const series = chart.addAreaSeries({
      lineColor: '#209dd7',
      topColor: 'rgba(32,157,215,0.28)',
      bottomColor: 'rgba(32,157,215,0.01)',
      lineWidth: 2,
      priceLineVisible: false,
    });

    chartRef.current = chart;
    seriesRef.current = series;

    const ro = new ResizeObserver(() => {
      chart.applyOptions({ width: el.clientWidth, height: el.clientHeight });
    });
    ro.observe(el);
    chart.applyOptions({ width: el.clientWidth, height: el.clientHeight });

    return () => {
      ro.disconnect();
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  // Reseed / extend the series as ticker or data changes.
  useEffect(() => {
    const series = seriesRef.current;
    if (!series || !ticker || !live) return;

    const spark = live.spark;
    if (spark.length === 0) return;

    // Synthesize a rising time axis from the spark index; the exact epoch does
    // not matter for a live "since page load" chart, only ordering.
    const base = Math.floor(Date.now() / 1000) - spark.length;
    const toData = (arr: number[]): LineData[] =>
      arr.map((v, i) => ({ time: (base + i) as UTCTimestamp, value: v }));

    if (lastTickerRef.current !== ticker) {
      series.setData(toData(spark));
      chartRef.current?.timeScale().fitContent();
      lastTickerRef.current = ticker;
      lastLenRef.current = spark.length;
      return;
    }

    // Same ticker, appended points: update only the latest.
    if (spark.length !== lastLenRef.current) {
      series.update({
        time: (base + spark.length - 1) as UTCTimestamp,
        value: spark[spark.length - 1],
      });
      lastLenRef.current = spark.length;
    }
  }, [ticker, live]);

  return (
    <div className="relative h-full w-full">
      <div ref={containerRef} className="h-full w-full" />
      {(!ticker || !live || live.spark.length === 0) && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center text-2xs uppercase tracking-widest text-ink-faint">
          {ticker ? 'Waiting for ticks…' : 'Select a ticker'}
        </div>
      )}
    </div>
  );
}
