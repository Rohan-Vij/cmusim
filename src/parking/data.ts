let once: Promise<unknown> | null = null;

/** public/data/parked_cars.json, fetched and parsed once for everybody who needs it (read only). */
export function parkedCars<T>(): Promise<T> {
  return (once ??= (async () => {
    const res = await fetch(`${import.meta.env.BASE_URL}data/parked_cars.json`);
    if (!res.ok) throw new Error(`parked_cars.json: HTTP ${res.status} (cd pipeline && uv run python build_parking.py)`);
    return res.json() as Promise<unknown>;
  })()) as Promise<T>;
}
