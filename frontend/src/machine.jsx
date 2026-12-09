import { Link, useLoaderData, useLocation, useNavigate } from 'react-router';

export function characteristicValue(characteristic) {
  return characteristic.unit ? characteristic.value + ' ' + characteristic.unit : characteristic.value;
}

export function MachinePage() {
  const machine = useLoaderData();
  const location = useLocation();
  const navigate = useNavigate();
  const backLabel = <><span aria-hidden="true">←</span> К списку моделей</>;

  return (
    <article className="catalog-detail">
      {location.state?.catalogSearch != null ? (
        <button className="catalog-text-button catalog-back" onClick={() => navigate(-1)} type="button">
          {backLabel}
        </button>
      ) : (
        <Link className="catalog-text-button catalog-back" to="/">{backLabel}</Link>
      )}
      <header className="catalog-detail-heading">
        <div>
          <p>{machine.category.name}</p>
          <h2>{machine.model_name}</h2>
        </div>
        <dl>
          <dt>Производитель</dt>
          <dd>{machine.manufacturer.name}</dd>
        </dl>
      </header>
      <h3>Технические характеристики</h3>
      {machine.characteristics.length ? (
        <dl className="catalog-specs">
          {machine.characteristics.map((characteristic, index) => (
            <div key={index}>
              <dt>{characteristic.name}</dt>
              <dd>{characteristicValue(characteristic)}</dd>
            </div>
          ))}
        </dl>
      ) : <p>Характеристики пока не указаны.</p>}
    </article>
  );
}
