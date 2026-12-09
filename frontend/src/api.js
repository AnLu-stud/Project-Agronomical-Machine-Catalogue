export const catalogFilters = [
  'category', 'search', 'manufacturer', 'min_power', 'max_power', 'drive',
];

export async function getCatalogData(path, signal) {
  const response = await fetch('/api/' + path, {
    headers: { Accept: 'application/json' },
    signal,
  });
  if (!response.ok) {
    throw new Response(null, { status: response.status });
  }
  return response.json();
}

function machineQuery(search) {
  const current = new URLSearchParams(search);
  const filters = new URLSearchParams();
  for (const name of catalogFilters) {
    const value = current.get(name);
    if (value) filters.set(name, value);
  }
  return filters;
}

export async function loadFilterOptions({ request }) {
  const [categories, manufacturers, { drives }] = await Promise.all([
    getCatalogData('categories/', request.signal),
    getCatalogData('manufacturers/', request.signal),
    getCatalogData('machine-filters/', request.signal),
  ]);
  return { categories, manufacturers, drives };
}

export function loadMachines({ request }) {
  const query = machineQuery(new URL(request.url).search);
  query.set('summary', 'true');
  return getCatalogData('machines/?' + query.toString(), request.signal);
}

export function reloadMachines({ currentUrl, nextUrl, defaultShouldRevalidate }) {
  if (currentUrl.search === nextUrl.search) return defaultShouldRevalidate;
  return machineQuery(currentUrl.search).toString() !== machineQuery(nextUrl.search).toString();
}

export function reloadFilterOptions({ currentUrl, nextUrl, defaultShouldRevalidate }) {
  return currentUrl.search === nextUrl.search && defaultShouldRevalidate;
}

export function loadMachine({ params, request }) {
  if (!/^\d+$/.test(params.id)) throw new Response(null, { status: 404 });
  return getCatalogData('machines/' + params.id + '/', request.signal);
}
