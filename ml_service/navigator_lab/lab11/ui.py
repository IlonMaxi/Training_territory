LAB11_HTML = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ИИ-навигатор Training Territory - ЛР 11</title>
<style>
:root {
  --blue: #1055f9;
  --blue-hover: #0d47d4;
  --white: #ffffff;
  --bg: #f5f7fa;
  --surface: #ffffff;
  --border: #dce2ec;
  --text-main: #111827;
  --text-secondary: #374151;
  --text-muted: #5b6677;
  --success-bg: #ecfdf3;
  --success-text: #065f46;
  --success-border: #a7f3d0;
  --warn-bg: #fffbeb;
  --warn-text: #92400e;
  --warn-border: #fde68a;
  --err-bg: #fef2f2;
  --err-text: #991b1b;
  --err-border: #fecaca;
  --radius: 10px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  background: var(--bg);
  color: var(--text-main);
  line-height: 1.45;
}
.wrap {
  max-width: 960px;
  margin: 0 auto;
  padding: 24px 18px 48px;
}
.top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}
.title {
  margin: 0;
  font-size: 21px;
  font-weight: 700;
}
.subtitle {
  margin: 3px 0 0;
  font-size: 13.5px;
  color: var(--text-secondary);
}
.health-pill {
  font-size: 12.5px;
  padding: 6px 12px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px;
  margin-bottom: 16px;
}
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}
.section-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.tip {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 1px solid var(--border);
  font-size: 11.5px;
  font-weight: 700;
  color: var(--text-secondary);
  cursor: help;
  user-select: none;
}
.tip-box {
  visibility: hidden;
  opacity: 0;
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  transform: translateX(-50%);
  width: 260px;
  padding: 8px 10px;
  border-radius: var(--radius);
  background: #111827;
  color: var(--white);
  font-size: 12px;
  font-weight: 400;
  line-height: 1.35;
  z-index: 20;
  pointer-events: none;
  transition: opacity 0.16s ease;
}
.tip:hover .tip-box, .tip:focus .tip-box {
  visibility: visible;
  opacity: 1;
}
.role-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
}
.role-label {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-secondary);
}
.role-btn {
  padding: 7px 14px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-main);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}
.role-btn.active {
  background: var(--blue);
  border-color: var(--blue);
  color: var(--white);
}
.input-row {
  display: flex;
  gap: 10px;
  margin-bottom: 14px;
}
.query-input {
  flex: 1;
  padding: 10px 13px;
  font-size: 14.5px;
  color: var(--text-main);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  outline: none;
}
.query-input:focus {
  border-color: var(--blue);
}
.send-btn {
  padding: 10px 18px;
  border: none;
  border-radius: var(--radius);
  background: var(--blue);
  color: var(--white);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s ease;
}
.send-btn:hover { background: var(--blue-hover); }
.presets-group {
  margin-top: 8px;
}
.presets-caption {
  font-size: 12.5px;
  color: var(--text-muted);
  margin-bottom: 7px;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}
.chip {
  padding: 6px 11px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text-main);
  font-size: 12.5px;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.chip:hover {
  border-color: var(--blue);
  background: var(--surface);
}
.chip.neg {
  color: var(--err-text);
  border-color: var(--err-border);
  background: var(--err-bg);
}
.banner {
  padding: 11px 14px;
  border-radius: var(--radius);
  font-size: 13.5px;
  font-weight: 600;
  margin-bottom: 14px;
  border: 1px solid var(--border);
}
.banner.ok { background: var(--success-bg); color: var(--success-text); border-color: var(--success-border); }
.banner.warn { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.banner.err { background: var(--err-bg); color: var(--err-text); border-color: var(--err-border); }
.suggestions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}
.sug-card {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 13px;
  background: var(--surface);
  transition: transform 0.15s ease, border-color 0.15s ease;
}
.sug-card:hover {
  border-color: var(--blue);
}
.sug-label {
  font-size: 15px;
  font-weight: 700;
  margin: 0 0 4px;
}
.sug-route {
  font-family: Consolas, monospace;
  font-size: 12px;
  color: var(--blue);
  margin-bottom: 9px;
}
.sug-meta {
  font-size: 12.5px;
  color: var(--text-secondary);
  margin: 3px 0;
}
.fallback-box {
  padding: 12px 14px;
  border-radius: var(--radius);
  border: 1px dashed var(--border);
  background: var(--bg);
  font-size: 13.5px;
  color: var(--text-secondary);
}
details {
  margin-top: 12px;
}
summary {
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
}
pre {
  margin: 8px 0 0;
  padding: 12px;
  border-radius: var(--radius);
  background: #111827;
  color: #f9fafb;
  font-size: 12px;
  overflow-x: auto;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition: none !important; }
}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <h1 class="title">ИИ-навигатор Training Territory - ЛР 11</h1>
      <p class="subtitle">Минимальный ML-модуль: проверка контракта, ролей и граничных входов</p>
    </div>
    <div id="healthPill" class="health-pill">Проверка сервера...</div>
  </div>

  <div class="card">
    <div class="role-row">
      <span class="role-label">Роль пользователя:</span>
      <button type="button" class="role-btn active" data-role="client" id="roleClient">Клиент (client)</button>
      <button type="button" class="role-btn" data-role="trainer" id="roleTrainer">Тренер (trainer)</button>
      <span class="tip" tabindex="0">?<span class="tip-box">Раздел «Питание» доступен только клиенту, а «Мои клиенты» - только тренеру. Фильтрация идёт до выбора трёх кнопок.</span></span>
    </div>

    <form id="queryForm" class="input-row">
      <input id="queryInput" class="query-input" type="text" value="когда следующая тренировка" placeholder="Введите запрос к навигатору (1..500 символов)">
      <button type="submit" class="send-btn">Проверить запрос</button>
    </form>

    <div class="presets-group">
      <div class="presets-caption">Готовые сценарии в один клик (позитивные, сложные и ошибки HTTP 400):</div>
      <div class="chips" id="presetChips"></div>
    </div>
  </div>

  <div class="card" id="resultCard">
    <div class="section-head">
      <h2 class="section-title">Ответ модуля
        <span class="tip" tabindex="0">?<span class="tip-box">Оценка score показывает косинусное сходство векторов TF-IDF (от 0 до 1), а не вероятность правильности ответа. Переход всегда требует подтверждения пользователя.</span></span>
      </h2>
    </div>
    <div id="statusBanner" class="banner ok">Нажмите «Проверить запрос» или выберите готовый сценарий выше.</div>
    <div id="suggestionsArea"></div>
    <details id="rawDetails">
      <summary>Показать полный JSON-ответ сервера (POST /intent)</summary>
      <pre id="rawJson">{}</pre>
    </details>
  </div>
</div>

<script>
let currentRole = 'client';

const PRESETS = [
  { label: 'Обычный: цена абонемента', role: 'client', payload: { text: 'цена абонемента', role: 'client' } },
  { label: 'Три кнопки: следующая тренировка', role: 'client', payload: { text: 'когда следующая тренировка', role: 'client' } },
  { label: 'Роль клиента -> «клиенты» (fallback)', role: 'client', payload: { text: 'клиенты', role: 'client' } },
  { label: 'Роль тренера -> «клиенты» (ok)', role: 'trainer', payload: { text: 'клиенты', role: 'trainer' } },
  { label: 'Вне темы: погода завтра', role: 'client', payload: { text: 'погода завтра', role: 'client' } },
  { label: 'Словоформа: абонемент (no_match)', role: 'client', payload: { text: 'абонемент', role: 'client' } },
  { label: 'Английский: my schedule', role: 'client', payload: { text: 'my schedule', role: 'client' } },
  { label: '400: пустая строка', neg: true, rawPayload: { text: '   ' } },
  { label: '400: 501 символ', neg: true, rawPayload: { text: 'а'.repeat(501) } },
  { label: '400: число 42 вместо строки', neg: true, rawPayload: { text: 42 } },
  { label: '400: массив вместо объекта', neg: true, rawPayload: ['расписание'] }
];

function setRole(role) {
  currentRole = role;
  document.getElementById('roleClient').classList.toggle('active', role === 'client');
  document.getElementById('roleTrainer').classList.toggle('active', role === 'trainer');
}

document.getElementById('roleClient').addEventListener('click', () => setRole('client'));
document.getElementById('roleTrainer').addEventListener('click', () => setRole('trainer'));

const chipsBox = document.getElementById('presetChips');
PRESETS.forEach((item) => {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'chip' + (item.neg ? ' neg' : '');
  btn.textContent = item.label;
  btn.addEventListener('click', () => {
    if (item.payload) {
      setRole(item.role);
      document.getElementById('queryInput').value = item.payload.text;
      sendPayload({ text: item.payload.text, role: item.role });
    } else {
      sendPayload(item.rawPayload);
    }
  });
  chipsBox.appendChild(btn);
});

document.getElementById('queryForm').addEventListener('submit', (e) => {
  e.preventDefault();
  const text = document.getElementById('queryInput').value;
  sendPayload({ text, role: currentRole });
});

async function loadHealth() {
  try {
    const r = await fetch('/health');
    const d = await r.json();
    document.getElementById('healthPill').textContent =
      `Модель: ${d.model} v${d.model_version} · train: ${d.train_size} фраз (${d.vocab_size} слов) · данные: ${d.data_version}`;
  } catch (e) {
    document.getElementById('healthPill').textContent = 'Сервер недоступен';
  }
}

function describeStatus(httpCode, body) {
  if (httpCode !== 200) {
    return { cls: 'err', text: `HTTP ${httpCode} · Ошибка ввода (${body.error}): ${body.message}` };
  }
  if (body.status === 'ok') {
    return { cls: 'ok', text: `HTTP 200 · Статус ok: предложено кнопок - ${body.suggestions.length} (требуется выбор пользователя)` };
  }
  if (body.status === 'off_topic') {
    return { cls: 'warn', text: 'HTTP 200 · Статус off_topic: запрос вне тематики платформы -> резервное ручное меню' };
  }
  if (body.status === 'fallback') {
    return { cls: 'warn', text: `HTTP 200 · Статус fallback: найденные разделы закрыты для роли ${body.role} -> резервное ручное меню` };
  }
  return { cls: 'warn', text: 'HTTP 200 · Статус no_match: совпадений со словарём train нет -> резервное ручное меню' };
}

async function sendPayload(payload) {
  const r = await fetch('/intent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify(payload)
  });
  const body = await r.json();
  const info = describeStatus(r.status, body);
  const banner = document.getElementById('statusBanner');
  banner.className = 'banner ' + info.cls;
  banner.textContent = info.text;

  const area = document.getElementById('suggestionsArea');
  area.innerHTML = '';
  if (r.status === 200 && Array.isArray(body.suggestions) && body.suggestions.length > 0) {
    const grid = document.createElement('div');
    grid.className = 'suggestions-grid';
    body.suggestions.forEach((s, idx) => {
      const card = document.createElement('div');
      card.className = 'sug-card';
      const title = document.createElement('div');
      title.className = 'sug-label';
      title.textContent = `${idx + 1}. ${s.label} (${s.intent})`;
      const route = document.createElement('div');
      route.className = 'sug-route';
      route.textContent = `${s.action} -> ${s.target}`;
      const m1 = document.createElement('div');
      m1.className = 'sug-meta';
      m1.textContent = `Эталон: ${s.matched_query_id} «${s.matched_text}»`;
      const m2 = document.createElement('div');
      m2.className = 'sug-meta';
      m2.textContent = `Сходство (score): ${s.score} · Общие слова: ${s.shared_words.join(', ')}`;
      card.append(title, route, m1, m2);
      grid.appendChild(card);
    });
    area.appendChild(grid);
  } else if (r.status === 200) {
    const fb = document.createElement('div');
    fb.className = 'fallback-box';
    fb.textContent = `Безопасный резервный шаг интерфейса: ${body.fallback_action} (открыть обычное меню разделов без ложного перехода).`;
    area.appendChild(fb);
  }

  document.getElementById('rawJson').textContent = JSON.stringify({ http_status: r.status, input: payload, output: body }, null, 2);
}

loadHealth().then(() => sendPayload({ text: 'когда следующая тренировка', role: 'client' }));
</script>
</body>
</html>
'''
