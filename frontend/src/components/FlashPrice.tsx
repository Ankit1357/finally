'use client';

import { useEffect, useRef, useState } from 'react';
import { price as fmtPrice } from '@/lib/format';

interface FlashPriceProps {
  value: number | null;
  // A monotonic tick counter. Each increment re-triggers the flash even if the
  // rounded price string is unchanged, matching real per-tick behavior.
  version?: number;
  className?: string;
  'data-testid'?: string;
}

/**
 * Renders a price and briefly flashes its background green (uptick) or red
 * (downtick) on change, fading over ~500ms via a CSS animation.
 */
export function FlashPrice({
  value,
  version,
  className = '',
  'data-testid': testId,
}: FlashPriceProps) {
  const [flash, setFlash] = useState<'up' | 'down' | null>(null);
  const prevRef = useRef<number | null>(null);
  const key = useRef(0);

  useEffect(() => {
    if (value === null) return;
    const prev = prevRef.current;
    if (prev !== null && value !== prev) {
      setFlash(value > prev ? 'up' : 'down');
      key.current += 1;
    }
    prevRef.current = value;
    // `version` is intentionally in deps so identical prices on a new tick still flash.
  }, [value, version]);

  const anim = flash === 'up' ? 'animate-flash-up' : flash === 'down' ? 'animate-flash-down' : '';

  return (
    <span
      key={key.current}
      data-testid={testId}
      className={`tnum inline-block rounded px-1 font-mono ${anim} ${className}`}
      data-flash={flash ?? undefined}
    >
      {fmtPrice(value)}
    </span>
  );
}
