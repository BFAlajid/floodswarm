/** What a phone lacks whose browser stopped getting updates. Comes first in the page and in its worker. */
for (const p of [Array.prototype, Object.getPrototypeOf(Uint8Array.prototype)] as { at?: unknown }[])
  if (!p.at)
    Object.defineProperty(p, "at", {
      configurable: true,
      writable: true,
      value(this: ArrayLike<unknown>, n: number) {
        return this[n < 0 ? this.length + n : n];
      },
    });
export {};
