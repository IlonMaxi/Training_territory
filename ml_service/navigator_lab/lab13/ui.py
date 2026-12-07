LAB13_HTML = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ИИ-навигатор Training Territory - ЛР 13 (Alpha-демонстратор)</title>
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
  max-width: 1060px;
  margin: 0 auto;
  padding: 24px 18px 48px;
}
.top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.title { margin: 0; font-size: 21px; font-weight: 700; }
.subtitle { margin: 3px 0 0; font-size: 13.5px; color: var(--text-secondary); }
.health-pill {
  font-size: 12.5px;
  padding: 6px 12px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.health-pill.fallback {
  background: var(--warn-bg);
  border-color: var(--warn-border);
  color: var(--warn-text);
  font-weight: 600;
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
  font-size: 15.5px;
  font-weight: 700;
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
}
.tip-box {
  visibility: hidden;
  opacity: 0;
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  transform: translateX(-50%);
  width: 280px;
  padding: 8px 10px;
  border-radius: var(--radius);
  background: #111827;
  color: var(--white);
  font-size: 12px;
  font-weight: 400;
  line-height: 1.35;
  z-index: 30;
  pointer-events: none;
  transition: opacity 0.16s ease;
}
.tip:hover .tip-box, .tip:focus .tip-box { visibility: visible; opacity: 1; }
.role-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}
.role-label { font-size: 13.5px; font-weight: 600; color: var(--text-secondary); }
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
.role-btn.active { background: var(--blue); border-color: var(--blue); color: var(--white); }
.input-row { display: flex; gap: 10px; margin-bottom: 14px; }
.query-input {
  flex: 1;
  padding: 10px 13px;
  font-size: 14.5px;
  color: var(--text-main);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  outline: none;
}
.query-input:focus { border-color: var(--blue); }
.btn-primary {
  padding: 9px 16px;
  border: none;
  border-radius: var(--radius);
  background: var(--blue);
  color: var(--white);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s ease;
}
.btn-primary:hover { background: var(--blue-hover); }
.btn-primary:disabled { opacity: 0.6; cursor: wait; }
.btn-outline {
  padding: 7px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text-main);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}
.btn-outline:hover { border-color: var(--blue); background: var(--bg); }
.presets-caption { font-size: 12.5px; color: var(--text-muted); margin-bottom: 7px; }
.chips { display: flex; flex-wrap: wrap; gap: 7px; }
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
.chip:hover { border-color: var(--blue); background: var(--surface); }
.banner {
  padding: 11px 14px;
  border-radius: var(--radius);
  font-size: 13.5px;
  font-weight: 600;
  margin-bottom: 12px;
  border: 1px solid var(--border);
}
.banner.ok { background: var(--success-bg); color: var(--success-text); border-color: var(--success-border); }
.banner.warn { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.banner.err { background: var(--err-bg); color: var(--err-text); border-color: var(--err-border); }
.banner.wait { background: var(--bg); color: var(--text-secondary); border-color: var(--border); }
.suggestions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}
.sug-card {
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px;
  background: var(--surface);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
}
.sug-label { font-size: 15.5px; font-weight: 700; margin: 0 0 4px; }
.sug-route { font-family: Consolas, monospace; font-size: 12px; color: var(--blue); margin-bottom: 6px; }
.badge-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
.badge {
  font-size: 11.5px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text-secondary);
}
.badge.lex { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.badge.exact { background: var(--success-bg); color: var(--success-text); border-color: var(--success-border); }
.sug-meta { font-size: 12.5px; color: var(--text-secondary); margin: 2px 0; }
.manual-menu {
  padding: 12px 14px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--bg);
  margin-top: 10px;
}
.manual-menu-title { font-size: 13px; font-weight: 700; margin-bottom: 8px; }
table { width: 100%; border-collapse: collapse; font-size: 12.8px; }
th, td { text-align: left; padding: 8px 9px; border-bottom: 1px solid var(--border); }
th { font-weight: 700; color: var(--text-secondary); background: var(--bg); }
details { margin-top: 12px; }
summary { cursor: pointer; font-size: 13px; font-weight: 600; color: var(--text-secondary); }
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
      <h1 class="title">ИИ-навигатор Training Territory - Alpha-демонстратор (ЛР 13)</h1>
      <p class="subtitle">Сквозной пользовательский сценарий: запрос -> подсказки (слой знаний / резервный TF-IDF) -> подтверждение перехода</p>
    </div>
    <div id="healthPill" class="health-pill">Проверка /health...</div>
  </div>

  <div id="modeWarning"></div>

  <div class="card">
    <div class="role-row">
      <span class="role-label">Роль пользователя:</span>
      <button type="button" class="role-btn active" id="roleClient">Клиент (client)</button>
      <button type="button" class="role-btn" id="roleTrainer">Тренер (trainer)</button>
      <span class="tip" tabindex="0">?<span class="tip-box">В учебной alpha-версии роль передаётся в JSON без Express-сессии. В основном приложении роль берётся из серверной сессии.</span></span>
    </div>

    <form id="queryForm" class="input-row">
      <input id="queryInput" class="query-input" type="text" value="абонемент" placeholder="Введите запрос к ИИ-навигатору...">
      <button id="submitBtn" type="submit" class="btn-primary">Найти раздел</button>
    </form>

    <div class="presets-caption">Сценарии проверки alpha-версии:</div>
    <div class="chips" id="presetChips"></div>
  </div>

  <div class="card">
    <div class="section-head">
      <h2 class="section-title">Результат запроса и выбор пользователя
        <span class="tip" tabindex="0">?<span class="tip-box">Система различает нормальную выдачу (ok), отсутствие совпадений (no_match), посторонний запрос (off_topic), ошибку ввода (HTTP 400) и резервный режим (fallback).</span></span>
      </h2>
    </div>

    <div id="intentBanner" class="banner wait">Ожидание ответа локального Alpha API...</div>
    <div id="suggestionsArea"></div>
    <div id="manualMenuArea"></div>
    <div id="feedbackBanner" style="margin-top: 12px;"></div>

    <details>
      <summary>Сырой JSON последнего HTTP-ответа</summary>
      <pre id="rawJson">{}</pre>
    </details>
  </div>

  <div class="card">
    <div class="section-head">
      <h2 class="section-title">Журнал подтверждённых действий (lab13/runtime/feedback.json)</h2>
      <span id="logCounters" style="font-size: 13px; color: var(--text-secondary);"></span>
    </div>
    <div style="overflow-x: auto;">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Действие</th>
            <th>Роль</th>
            <th>Эталон</th>
            <th>Выбранный раздел</th>
            <th>Статус</th>
            <th>Автообучение</th>
          </tr>
        </thead>
        <tbody id="logTableBody"></tbody>
      </table>
    </div>
  </div>
</div>

<script>
let currentRole = 'client';
let lastRequestId = null;

const PRESETS = [
  { label: 'Нормальный (словарь): «абонемент»', role: 'client', text: 'абонемент' },
  { label: 'Нормальный / резервный TF-IDF: «цена абонемента»', role: 'client', text: 'цена абонемента' },
  { label: 'Ошибка ввода (HTTP 400): пустая строка', role: 'client', text: '   ' },
  { label: 'Другой язык (no_match): «my subscription»', role: 'client', text: 'my subscription' },
  { label: 'Вне темы (off_topic): «погода завтра»', role: 'client', text: 'погода завтра' },
  { label: 'Ролевой фильтр (fallback): «подопечные» (клиент)', role: 'client', text: 'подопечные' }
];

const MANUAL_SECTIONS = {
  client: [
    { intent: 'subscription', label: 'Подписка и оплата' },
    { intent: 'schedule', label: 'Расписание' },
    { intent: 'nutrition', label: 'Питание' },
    { intent: 'workout', label: 'Примеры тренировок' },
    { intent: 'progress', label: 'Прогресс и замеры' }
  ],
  trainer: [
    { intent: 'clients', label: 'Мои клиенты' },
    { intent: 'schedule', label: 'Расписание' },
    { intent: 'subscription', label: 'Подписка и оплата' },
    { intent: 'workout', label: 'Примеры тренировок' }
  ]
};

function setRole(role) {
  currentRole = role;
  document.getElementById('roleClient').classList.toggle('active', role === 'client');
  document.getElementById('roleTrainer').classList.toggle('active', role === 'trainer');
}

document.getElementById('roleClient').addEventListener('click', () => setRole('client'));
document.getElementById('roleTrainer').addEventListener('click', () => setRole('trainer'));

const chipsBox = document.getElementById('presetChips');
PRESETS.forEach((p) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'chip';
  b.textContent = p.label;
  b.addEventListener('click', () => {
    setRole(p.role);
    document.getElementById('queryInput').value = p.text;
    runIntent(p.text, p.role);
  });
  chipsBox.appendChild(b);
});

document.getElementById('queryForm').addEventListener('submit', (e) => {
  e.preventDefault();
  runIntent(document.getElementById('queryInput').value, currentRole);
});

async function refreshHealthAndLog() {
  const [hr, fr] = await Promise.all([fetch('/health'), fetch('/feedback')]);
  const hd = await hr.json();
  const fd = await fr.json();
  const pill = document.getElementById('healthPill');
  pill.className = 'health-pill' + (hd.simulate_failure ? ' fallback' : '');
  pill.textContent = hd.simulate_failure
    ? `РЕЗЕРВНЫЙ РЕЖИМ (fallback) · Словарь отключён · Данные ${hd.data_version}`
    : `Alpha ${hd.alpha_version} · Модель v${hd.model_version} · Словарь v${hd.lexicon_version} · Данные ${hd.data_version}`;

  const warnBox = document.getElementById('modeWarning');
  warnBox.innerHTML = '';
  if (hd.simulate_failure) {
    const d = document.createElement('div');
    d.className = 'banner warn';
    d.textContent = 'Активен контролируемый резервный режим (--simulate-failure): словарь синонимов отключён, работает резервный буквальный TF-IDF и штатное ручное меню.';
    warnBox.appendChild(d);
  }

  document.getElementById('logCounters').textContent =
    `Всего событий: ${fd.total_events} · Записано (recorded): ${fd.recorded} · На проверке (pending_review): ${fd.pending_review}`;

  const tbody = document.getElementById('logTableBody');
  tbody.innerHTML = '';
  if (!fd.events || fd.events.length === 0) {
    const tr = document.createElement('tr');
    const td = document.createElement('td');
    td.colSpan = 7;
    td.textContent = 'Журнал пока пуст.';
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }
  fd.events.slice().reverse().forEach((ev) => {
    const tr = document.createElement('tr');
    const cells = [
      ev.event_id,
      ev.action,
      ev.actor_role,
      ev.record_id ? `${ev.record_id} (${ev.current_record_label})` : '-',
      ev.selected_intent || ev.proposed_intent || '-',
      ev.review_status,
      ev.model_updated ? 'да' : 'нет (false)'
    ];
    cells.forEach((val) => {
      const td = document.createElement('td');
      td.textContent = val;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
}

function renderManualMenu(role) {
  const box = document.getElementById('manualMenuArea');
  box.innerHTML = '';
  const wrap = document.createElement('div');
  wrap.className = 'manual-menu';
  const title = document.createElement('div');
  title.className = 'manual-menu-title';
  title.textContent = 'Штатное ручное меню разделов (manual_menu) - резервный переход без ML:';
  const row = document.createElement('div');
  row.className = 'chips';
  (MANUAL_SECTIONS[role] || MANUAL_SECTIONS.client).forEach((sec) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn-outline';
    btn.textContent = `${sec.label} (${sec.intent})`;
    btn.addEventListener('click', () => sendFeedback({
      request_id: lastRequestId,
      action: 'select',
      actor_role: currentRole,
      selected_intent: sec.intent,
      note: 'выбор раздела через штатное ручное меню'
    }));
    row.appendChild(btn);
  });
  wrap.append(title, row);
  box.appendChild(wrap);
}

async function runIntent(text, role) {
  const banner = document.getElementById('intentBanner');
  const area = document.getElementById('suggestionsArea');
  const menuArea = document.getElementById('manualMenuArea');
  const btn = document.getElementById('submitBtn');
  document.getElementById('feedbackBanner').innerHTML = '';
  area.innerHTML = '';
  menuArea.innerHTML = '';
  banner.className = 'banner wait';
  banner.textContent = 'Ожидание ответа локального Alpha API...';
  btn.disabled = true;

  try {
    const r = await fetch('/intent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify({ text, role })
    });
    const body = await r.json();
    document.getElementById('rawJson').textContent = JSON.stringify({ endpoint: 'POST /intent', http_status: r.status, output: body }, null, 2);

    if (r.status !== 200) {
      banner.className = 'banner err';
      banner.textContent = `HTTP ${r.status} · Ошибка ввода (${body.error}): ${body.message}`;
      return;
    }

    lastRequestId = body.request_id;
    if (body.status === 'ok') {
      banner.className = 'banner ok';
      banner.textContent = `HTTP 200 · status = ok · ${body.message}`;
    } else if (body.status === 'fallback') {
      banner.className = 'banner warn';
      banner.textContent = `HTTP 200 · status = fallback (${body.fallback_mode}) · ${body.message}`;
    } else {
      banner.className = 'banner warn';
      banner.textContent = `HTTP 200 · status = ${body.status} · ${body.message}`;
    }

    if (body.suggestions && body.suggestions.length > 0) {
      const grid = document.createElement('div');
      grid.className = 'suggestions-grid';
      body.suggestions.forEach((s) => {
        const card = document.createElement('div');
        card.className = 'sug-card';
        const topDiv = document.createElement('div');
        const t = document.createElement('div');
        t.className = 'sug-label';
        t.textContent = `${s.label} (${s.intent})`;
        const route = document.createElement('div');
        route.className = 'sug-route';
        route.textContent = `${s.action} -> ${s.target}`;
        const badges = document.createElement('div');
        badges.className = 'badge-row';
        const b1 = document.createElement('span');
        b1.className = 'badge ' + (s.selection_basis === 'lexicon_normalized' ? 'lex' : 'exact');
        b1.textContent = s.selection_basis === 'lexicon_normalized' ? 'Словарь знаний (lexicon_normalized)' : 'Буквальный TF-IDF (exact_train_words)';
        const b2 = document.createElement('span');
        b2.className = 'badge';
        b2.textContent = `Допуск: ${s.record_status}`;
        badges.append(b1, b2);
        const m1 = document.createElement('div');
        m1.className = 'sug-meta';
        m1.textContent = `Источник: ${s.matched_query_id} «${s.matched_text}» (${s.source})`;
        const m2 = document.createElement('div');
        m2.className = 'sug-meta';
        m2.textContent = `Косинусное сходство: ${s.score}`;
        topDiv.append(t, route, badges, m1, m2);

        const bSel = document.createElement('button');
        bSel.type = 'button';
        bSel.className = 'btn-primary';
        bSel.textContent = 'Подтвердить переход (select)';
        bSel.addEventListener('click', () => sendFeedback({
          request_id: lastRequestId,
          record_id: s.matched_query_id,
          action: 'select',
          actor_role: currentRole,
          selected_intent: s.intent
        }));

        card.append(topDiv, bSel);
        grid.appendChild(card);
      });
      area.appendChild(grid);
    }

    if (body.fallback_action === 'manual_menu') {
      renderManualMenu(body.role);
    }
  } finally {
    btn.disabled = false;
  }
}

async function sendFeedback(payload) {
  const r = await fetch('/feedback', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify(payload)
  });
  const body = await r.json();
  document.getElementById('rawJson').textContent = JSON.stringify({ endpoint: 'POST /feedback', http_status: r.status, input: payload, output: body }, null, 2);

  const fbBox = document.getElementById('feedbackBanner');
  fbBox.innerHTML = '';
  const d = document.createElement('div');
  if (r.status !== 200) {
    d.className = 'banner err';
    d.textContent = `HTTP ${r.status} (${body.error}): ${body.message}`;
  } else {
    d.className = 'banner ok';
    d.textContent = `Выбор подтверждён: ${body.event_id} (${body.status}), переход -> ${body.ui_next_step}, model_updated = ${body.model_updated}.`;
  }
  fbBox.appendChild(d);
  await refreshHealthAndLog();
}

refreshHealthAndLog().then(() => runIntent('абонемент', 'client'));
</script>
</body>
</html>
'''
