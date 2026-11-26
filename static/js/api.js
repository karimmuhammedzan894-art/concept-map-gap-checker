// Обёртка над fetch для REST API бэкенда.
export async function api(method, path, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch('/api' + path, opts);
  } catch (e) {
    throw new Error('Нет связи с сервером. Он запущен?');
  }
  if (res.status === 204) return null;
  const text = await res.text();
  let data = text;
  try { data = JSON.parse(text); } catch (_) { /* не JSON — оставим текстом */ }
  if (!res.ok) {
    const err = new Error((data && data.detail) || res.statusText);
    err.data = data;        // здесь, например, поле cycle при ошибке цикла
    err.status = res.status;
    throw err;
  }
  return data;
}

// Скачать текст как файл (для экспорта)
export function downloadFile(filename, text, mime) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
