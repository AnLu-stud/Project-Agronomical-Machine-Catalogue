import { useRef, useState } from 'react';
import { Form, Link, useActionData, useLoaderData, useNavigation } from 'react-router';

function EditorError() {
  const error = useActionData()?.error;
  return error ? <p className="editor-error" role="alert">{error}</p> : null;
}

function EditorLogin({ csrfToken, busy }) {
  return (
    <section className="editor-page">
      <h2>Вход редактора</h2>
      <Form method="post" className="editor-form editor-login">
        <input type="hidden" name="csrfToken" value={csrfToken} />
        <label>
          Имя пользователя
          <input name="username" autoComplete="username" maxLength={150} required />
        </label>
        <label>
          Пароль
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <EditorError />
        <div><button className="catalog-primary-button" disabled={busy}>Войти</button></div>
      </Form>
    </section>
  );
}

export function EditorPage() {
  const { session, drafts } = useLoaderData();
  const busy = useNavigation().state !== 'idle';
  if (!session.username) return <EditorLogin csrfToken={session.csrfToken} busy={busy} />;

  return (
    <section className="editor-page">
      <header className="editor-page-heading">
        <h2>Мои черновики</h2>
        <Form method="post" className="editor-account">
          <input type="hidden" name="csrfToken" value={session.csrfToken} />
          <span>{session.username}</span>
          <button className="catalog-text-button" name="intent" value="logout" disabled={busy}>
            Выйти
          </button>
        </Form>
      </header>
      <EditorError />
      <Link to="new" className="catalog-primary-button editor-create">Создать черновик</Link>
      {drafts.length ? (
        <ul className="editor-drafts">
          {drafts.map((draft) => (
            <li key={draft.id}>
              <Link className="catalog-text-button" to={`drafts/${draft.id}`}>{draft.model_name}</Link>
              <p>{draft.category.name} · {draft.manufacturer.name}</p>
            </li>
          ))}
        </ul>
      ) : <p className="catalog-empty">Черновиков пока нет.</p>}
    </section>
  );
}

function DraftSelect({ name, label, value, options }) {
  return (
    <label>
      {label}
      <select name={name} defaultValue={value ?? ''} required>
        <option value="" disabled>Выберите из списка</option>
        {options.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
      </select>
    </label>
  );
}

function DraftForm({ session, categories, manufacturers, draft }) {
  const [rows, setRows] = useState(() => (
    (draft?.characteristics ?? []).map((characteristic, index) => ({ ...characteristic, key: index }))
  ));
  const nextRow = useRef(rows.length);
  const busy = useNavigation().state !== 'idle';
  const canSave = categories.length > 0 && manufacturers.length > 0;

  function addRow() {
    const key = nextRow.current++;
    setRows((current) => [...current, { key, name: '', value: '', unit: '' }]);
  }

  function removeRow(key) {
    setRows((current) => current.filter((row) => row.key !== key));
  }

  function confirmDelete(event) {
    if (!window.confirm('Удалить этот черновик и его характеристики?')) event.preventDefault();
  }

  return (
    <section className="editor-page">
      <Link to="/editor" className="catalog-text-button catalog-back">
        <span aria-hidden="true">←</span> К черновикам
      </Link>
      <h2>{draft ? 'Редактирование черновика' : 'Новый черновик'}</h2>
      <Form method="post" className="editor-form">
        <input type="hidden" name="csrfToken" value={session.csrfToken} />
        <label>
          Название модели
          <input name="model_name" defaultValue={draft?.model_name} maxLength={150} required />
        </label>
        <div className="editor-fields">
          <DraftSelect name="category" label="Категория" value={draft?.category} options={categories} />
          <DraftSelect
            name="manufacturer" label="Производитель" value={draft?.manufacturer} options={manufacturers}
          />
        </div>
        {!canSave && <p>Для сохранения нужны категории и производители в справочниках.</p>}
        <fieldset className="editor-characteristics">
          <legend>Технические характеристики</legend>
          {rows.map((row, index) => (
            <div className="editor-characteristic" key={row.key} role="group" aria-label={`Характеристика ${index + 1}`}>
              <label>
                Название
                <input name="characteristic_name" defaultValue={row.name} maxLength={150} required />
              </label>
              <label>
                Значение
                <input name="characteristic_value" defaultValue={row.value} maxLength={255} required />
              </label>
              <label>
                Ед. измерения
                <input name="characteristic_unit" defaultValue={row.unit} maxLength={50} />
              </label>
              <button
                className="catalog-text-button editor-remove"
                type="button"
                onClick={() => removeRow(row.key)}
                aria-label={`Убрать характеристику ${index + 1}`}
              >
                Убрать
              </button>
            </div>
          ))}
          <button className="catalog-text-button" type="button" onClick={addRow}>Добавить характеристику</button>
        </fieldset>
        <EditorError />
        <div className="editor-actions">
          <button className="catalog-primary-button" disabled={busy || !canSave}>Сохранить черновик</button>
          {draft && (
            <button
              className="catalog-text-button editor-remove"
              name="intent"
              value="delete"
              formNoValidate
              onClick={confirmDelete}
              disabled={busy}
            >
              Удалить черновик
            </button>
          )}
        </div>
      </Form>
    </section>
  );
}

export function DraftPage() {
  const page = useLoaderData();
  return <DraftForm key={page.draft?.id ?? 'new'} {...page} />;
}
