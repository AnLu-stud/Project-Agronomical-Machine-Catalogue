import { useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import {
  createBrowserRouter,
  isRouteErrorResponse,
  Link,
  NavLink,
  Outlet,
  ScrollRestoration,
  useLocation,
  useMatches,
  useRevalidator,
  useRouteError,
} from 'react-router';
import { RouterProvider } from 'react-router/dom';

import {
  loadFilterOptions, loadMachine, loadMachines, reloadFilterOptions, reloadMachines,
} from './api.js';
import headerImage from './assets/catalog-header.jpg';
import { CatalogPage } from './catalog.jsx';
import { loadDraftForm, loadEditor, submitDraft, submitSession } from './editor-api.js';
import { DraftPage, EditorPage } from './editor.jsx';
import { MachinePage } from './machine.jsx';
import './styles.css';

function Layout() {
  const { pathname } = useLocation();
  const main = useRef(null);
  const previousPath = useRef(pathname);
  const machine = useMatches().find((match) => match.id === 'machine')?.data;

  useEffect(() => {
    document.title = machine ? machine.model_name + ' · Каталог сельхозтехники' : 'Каталог сельхозтехники';
  }, [machine]);

  useEffect(() => {
    if (previousPath.current !== pathname) {
      main.current?.focus({ preventScroll: true });
      previousPath.current = pathname;
    }
  }, [pathname]);

  return (
    <>
      <a className="skip-link" href="#main-content">К содержимому</a>
      <div className="catalog-shell">
        <header className="catalog-masthead">
          <div className="catalog-masthead-title">
            <h1><Link to="/">Сельхозтехника. <span>Каталог</span></Link></h1>
            <NavLink to="/editor" className="catalog-text-button">Редактору</NavLink>
          </div>
          <div className="catalog-illustration" aria-hidden="true">
            <img src={headerImage} alt="" width="840" height="280" />
          </div>
        </header>
        <main id="main-content" ref={main} tabIndex={-1}>
          <Outlet />
        </main>
      </div>
      <ScrollRestoration />
    </>
  );
}

function PageLoading() {
  return <p className="page-status" role="status">Загружаем данные…</p>;
}

function PageError() {
  const error = useRouteError();
  const { pathname, state } = useLocation();
  const revalidator = useRevalidator();
  const status = isRouteErrorResponse(error) ? error.status : null;

  if (status === 404 || status === 400) {
    const inEditor = pathname.startsWith('/editor/');
    return (
      <section className="page-status">
        <h2>{status === 404 ? 'Страница не найдена' : 'Некорректные фильтры'}</h2>
        <Link
          to={inEditor ? '/editor' : { pathname: '/', search: state?.catalogSearch ?? '' }}
          className="catalog-text-button"
        >
          {inEditor ? 'Вернуться к черновикам' : 'Вернуться к каталогу'}
        </Link>
      </section>
    );
  }

  return (
    <section className="page-status">
      <h2>Не удалось загрузить данные</h2>
      <button
        className="catalog-primary-button"
        disabled={revalidator.state === 'loading'}
        onClick={() => revalidator.revalidate()}
        type="button"
      >
        {revalidator.state === 'loading' ? 'Загрузка…' : 'Повторить'}
      </button>
    </section>
  );
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      {
        id: 'filter-options',
        loader: loadFilterOptions,
        shouldRevalidate: reloadFilterOptions,
        errorElement: <PageError />,
        hydrateFallbackElement: <PageLoading />,
        children: [
          {
            index: true,
            loader: loadMachines,
            shouldRevalidate: reloadMachines,
            element: <CatalogPage />,
          },
        ],
      },
      {
        id: 'machine',
        path: 'machines/:id',
        loader: loadMachine,
        element: <MachinePage />,
        errorElement: <PageError />,
        hydrateFallbackElement: <PageLoading />,
      },
      {
        path: 'editor',
        errorElement: <PageError />,
        hydrateFallbackElement: <PageLoading />,
        children: [
          { index: true, loader: loadEditor, action: submitSession, element: <EditorPage /> },
          { path: 'new', loader: loadDraftForm, action: submitDraft, element: <DraftPage /> },
          { path: 'drafts/:id', loader: loadDraftForm, action: submitDraft, element: <DraftPage /> },
        ],
      },
      { path: '*', loader: () => { throw new Response(null, { status: 404 }); }, errorElement: <PageError /> },
    ],
  },
]);

createRoot(document.getElementById('root')).render(<RouterProvider router={router} />);
