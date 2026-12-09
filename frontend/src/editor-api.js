import { data, redirect } from 'react-router';

import { getCatalogData } from './api.js';

const sessionPath = 'editor/session/';
const draftsPath = 'editor/drafts/';

export async function loadEditor({ request }) {
  const session = await getCatalogData(sessionPath, request.signal);
  const drafts = session.username ? await getCatalogData(draftsPath, request.signal) : [];
  return { session, drafts };
}

export async function loadDraftForm({ params, request }) {
  if (params.id && !/^\d+$/.test(params.id)) throw new Response(null, { status: 404 });

  const { signal } = request;
  const session = await getCatalogData(sessionPath, signal);
  if (!session.username) return redirect('/editor');

  const [categories, manufacturers, draft] = await Promise.all([
    getCatalogData('categories/', signal),
    getCatalogData('manufacturers/', signal),
    params.id ? getCatalogData(draftsPath + params.id + '/', signal) : null,
  ]);
  return { session, categories, manufacturers, draft };
}

async function submitEditor(request, form, path, method, payload, validationMessage) {
  let response;
  try {
    response = await fetch('/api/' + path, {
      method,
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'X-CSRFToken': form.get('csrfToken'),
      },
      body: JSON.stringify(payload),
      signal: request.signal,
    });
  } catch (error) {
    if (request.signal.aborted) throw error;
    return data({ error: 'Сервер недоступен. Повторите попытку.' }, { status: 503 });
  }
  if (response.ok) return redirect('/editor');

  const messages = {
    400: validationMessage,
    403: 'Не удалось подтвердить сеанс. Войдите заново и повторите действие.',
    404: 'Черновик недоступен. Вернитесь к списку черновиков.',
  };
  return data(
    { error: messages[response.status] || 'Не удалось выполнить действие. Повторите попытку.' },
    { status: response.status },
  );
}

export async function submitSession({ request }) {
  const form = await request.formData();
  if (form.get('intent') === 'logout') {
    return submitEditor(request, form, sessionPath, 'DELETE');
  }
  return submitEditor(
    request, form, sessionPath, 'POST',
    { username: form.get('username'), password: form.get('password') },
    'Проверьте имя пользователя и пароль редактора.',
  );
}

export async function submitDraft({ params, request }) {
  const form = await request.formData();
  if (params.id && !/^\d+$/.test(params.id)) throw new Response(null, { status: 404 });

  const path = params.id ? draftsPath + params.id + '/' : draftsPath;
  if (params.id && form.get('intent') === 'delete') {
    return submitEditor(request, form, path, 'DELETE');
  }
  const values = form.getAll('characteristic_value');
  const units = form.getAll('characteristic_unit');
  return submitEditor(
    request, form, path, params.id ? 'PUT' : 'POST',
    {
      model_name: form.get('model_name'),
      category: form.get('category'),
      manufacturer: form.get('manufacturer'),
      characteristics: form.getAll('characteristic_name').map((name, index) => ({
        name, value: values[index], unit: units[index],
      })),
    },
    'Проверьте название модели, справочники и заполнение характеристик.',
  );
}
