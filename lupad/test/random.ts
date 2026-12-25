/** Random numbers from 0 to 1 that come out the same for the same seed (mulberry32, 4 billion numbers before it repeats).
 *  The first tests used a home-made generator that began to repeat itself after ten thousand numbers, so they flew the same operations again and again. */
export function random(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
