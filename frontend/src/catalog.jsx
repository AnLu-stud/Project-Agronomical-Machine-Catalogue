import { useRef, useState } from 'react';
import { Link, useLoaderData, useLocation, useNavigation, useRouteLoaderData, useSearchParams } from 'react-router';

import { catalogFilters } from './api.js';
import { characteristicValue } from './machine.jsx';

const sidebarFilters = catalogFilters.filter((name) => name !== 'category');
const modelWord = { one: 'модель', few: 'модели', many: 'моделей' };
const pluralRules = new Intl.PluralRules('ru');
const byModelName = new Intl.Collator('ru', { numeric: true });

function CatalogSidebar({ options, params, pending, updateQuery }) {
  const form = useRef(null);
  const [rangeError, setRangeError] = useState(false);
  const selectedManufacturer = params.get('manufacturer') ?? '';
  const selectedDrive = params.get('drive') ?? '';
  const hasSidebarFilters = sidebarFilters.some((name) => params.has(name));

  function applyFilters(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const lower = fields.get('min_power');
    const upper = fields.get('max_power');
    if (lower && upper && Number(lower) > Number(upper)) {
      setRangeError(true);
      form.current.elements.max_power.focus();
      return;
    }
    updateQuery((query) => {
      for (const name of sidebarFilters) {
        const value = fields.get(name).trim();
        if (value) query.set(name, value);
        else query.delete(name);
      }
    });
  }

  function resetFilters() {
    form.current.reset();
    setRangeError(false);
    if (hasSidebarFilters) {
      updateQuery((query) => sidebarFilters.forEach((name) => query.delete(name)));
    }
  }

  return (
    <aside className="catalog-sidebar">
      <form ref={form} onSubmit={applyFilters} aria-label="Фильтры каталога">
        <div className="catalog-filter-title">
          <h2>Фильтры</h2>
          <button type="button" className="catalog-text-button" onClick={resetFilters} disabled={pending}>
            Сбросить
          </button>
        </div>
        <label>Название модели
          <input name="search" type="search" placeholder="Например, Заря" maxLength={150} defaultValue={params.get('search') ?? ''} />
        </label>
        <label>Производитель
          <select name="manufacturer" defaultValue={selectedManufacturer}>
            <option value="">Все</option>
            {selectedManufacturer && !options.manufacturers.some((item) => String(item.id) === selectedManufacturer) && (
              <option value={selectedManufacturer}>Производитель {selectedManufacturer}</option>
            )}
            {options.manufacturers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
        <fieldset className="catalog-power" onInput={() => setRangeError(false)}>
          <legend>Мощность, л. с.</legend>
          <div>
            <label>От
              <input name="min_power" type="number" min="0" max="9999999999.99" step="0.01" inputMode="decimal" defaultValue={params.get('min_power') ?? ''} />
            </label>
            <label>До
              <input
                name="max_power"
                type="number"
                min="0"
                max="9999999999.99"
                step="0.01"
                inputMode="decimal"
                defaultValue={params.get('max_power') ?? ''}
                aria-invalid={rangeError || undefined}
                aria-describedby={rangeError ? 'power-error' : undefined}
              />
            </label>
          </div>
          {rangeError && <p id="power-error" className="catalog-filter-error" role="alert">Укажи верхнюю границу не меньше нижней.</p>}
        </fieldset>
        <label>Привод
          <select name="drive" defaultValue={selectedDrive}>
            <option value="">Любой</option>
            {selectedDrive && !options.drives.includes(selectedDrive) && (
              <option value={selectedDrive}>{selectedDrive}</option>
            )}
            {options.drives.map((drive) => <option key={drive}>{drive}</option>)}
          </select>
        </label>
        <button type="submit" className="catalog-primary-button catalog-apply" disabled={pending}>Применить</button>
      </form>
    </aside>
  );
}

function MachineSummary({ machine, className }) {
  const characteristic = machine.primary_characteristic;
  return (
    <span className={className}>
      {characteristic ? (
        <><span>{characteristic.name}</span><strong>{characteristicValue(characteristic)}</strong></>
      ) : <span>Характеристики не указаны</span>}
    </span>
  );
}

function MachineResults({ machines, mode, catalogSearch }) {
  if (mode === 'list') {
    return (
      <table className="catalog-table" aria-label="Модели техники">
        <thead>
          <tr>
            <th scope="col">Модель</th>
            <th scope="col" className="catalog-wide-cell">Категория</th>
            <th scope="col" className="catalog-wide-cell">Производитель</th>
            <th scope="col">Характеристика</th>
          </tr>
        </thead>
        <tbody>
          {machines.map((machine) => (
            <tr key={machine.id}>
              <th scope="row">
                <Link to={'machines/' + machine.id} state={{ catalogSearch }} className="catalog-text-button">
                  {machine.model_name}
                </Link>
                <span className="catalog-compact-meta">{machine.category.name} · {machine.manufacturer.name}</span>
              </th>
              <td className="catalog-wide-cell">{machine.category.name}</td>
              <td className="catalog-wide-cell">{machine.manufacturer.name}</td>
              <td><MachineSummary machine={machine} className="catalog-table-spec" /></td>
            </tr>
          ))}
        </tbody>
      </table>
    );
  }

  return (
    <ul className="catalog-tiles" aria-label="Модели техники">
      {machines.map((machine) => (
        <li key={machine.id}>
          <Link to={'machines/' + machine.id} state={{ catalogSearch }} className="catalog-tile">
            <span className="catalog-category">{machine.category.name}</span>
            <strong className="catalog-name">{machine.model_name}</strong>
            <span className="catalog-maker">{machine.manufacturer.name}</span>
            <MachineSummary machine={machine} className="catalog-tile-spec" />
            <span className="catalog-arrow" aria-hidden="true">→</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function CatalogPage() {
  const machines = useLoaderData();
  const options = useRouteLoaderData('filter-options');
  const { search } = useLocation();
  const [params, setParams] = useSearchParams();
  const navigation = useNavigation();
  const pending = navigation.state === 'loading' && navigation.location?.pathname === '/';
  const category = params.get('category') ?? '';
  const sort = params.get('sort') === 'desc' ? 'desc' : 'asc';
  const mode = params.get('view') === 'list' ? 'list' : 'tiles';
  const direction = sort === 'desc' ? -1 : 1;
  const sorted = machines.toSorted((first, second) =>
    direction * byModelName.compare(first.model_name, second.model_name)
  );
  const categoryName = options.categories.find((item) => String(item.id) === category)?.name;
  const sidebarKey = JSON.stringify(sidebarFilters.map((name) => params.get(name)));

  function updateQuery(update) {
    const latest = pending ? navigation.location.search : search;
    const next = new URLSearchParams(latest);
    update(next);
    if (next.toString() !== latest.slice(1)) setParams(next, { preventScrollReset: true });
  }

  function setOption(name, value) {
    updateQuery((next) => {
      if (value) next.set(name, value);
      else next.delete(name);
    });
  }

  return (
    <>
      <nav className="catalog-categories" aria-label="Категории техники">
        <button type="button" aria-pressed={!category} onClick={() => setOption('category', '')}>Все модели</button>
        {options.categories.map((item) => (
          <button
            type="button"
            key={item.id}
            aria-pressed={category === String(item.id)}
            onClick={() => setOption('category', item.id)}
          >
            {item.name}
          </button>
        ))}
      </nav>

      <div className="catalog-body">
        <CatalogSidebar key={sidebarKey} options={options} params={params} pending={pending} updateQuery={updateQuery} />
        <section className="catalog-results" aria-labelledby="results-title" aria-busy={pending}>
          <div className="catalog-results-title">
            <h2 id="results-title">{categoryName ?? 'Все модели'}</h2>
            <span className="catalog-count" aria-live="polite">
              {machines.length} {modelWord[pluralRules.select(machines.length)]}
            </span>
          </div>
          <div className="catalog-toolbar">
            <label>Сортировка
              <select value={sort} onChange={(event) => setOption('sort', event.target.value === 'desc' ? 'desc' : '')}>
                <option value="asc">Название А–Я</option>
                <option value="desc">Название Я–А</option>
              </select>
            </label>
            <div className="catalog-modes" role="group" aria-label="Вид каталога">
              <button type="button" aria-pressed={mode === 'tiles'} onClick={() => setOption('view', '')}>Плитки</button>
              <button type="button" aria-pressed={mode === 'list'} onClick={() => setOption('view', 'list')}>Список</button>
            </div>
          </div>
          {machines.length ? (
            <MachineResults machines={sorted} mode={mode} catalogSearch={search} />
          ) : (
            <div className="catalog-empty">
              <p>По вашему запросу ничего не найдено.</p>
              {catalogFilters.some((name) => params.has(name)) && (
                <button
                  type="button"
                  className="catalog-text-button"
                  onClick={() => updateQuery((query) => catalogFilters.forEach((name) => query.delete(name)))}
                >
                  Сбросить все фильтры
                </button>
              )}
            </div>
          )}
        </section>
      </div>
    </>
  );
}
