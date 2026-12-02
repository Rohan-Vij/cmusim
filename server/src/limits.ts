/** Token bucket: `rate` tokens per second, at most `burst` stored. Times in ms (performance.now()). */
export class TokenBucket {
  tokens: number;
  private at: number;
  readonly rate: number;
  readonly burst: number;

  constructor(rate: number, burst: number, now = performance.now()) {
    this.rate = rate;
    this.burst = burst;
    this.tokens = burst;
    this.at = now;
  }

  /** Take `n` tokens if available. */
  take(n = 1, now = performance.now()): boolean {
    this.refill(now);
    if (this.tokens < n) return false;
    this.tokens -= n;
    return true;
  }

  refill(now = performance.now()): void {
    if (now > this.at) {
      this.tokens = Math.min(this.burst, this.tokens + ((now - this.at) / 1000) * this.rate);
      this.at = now;
    }
  }
}
