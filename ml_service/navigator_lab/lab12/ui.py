LAB12_HTML = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ИИ-навигатор Training Territory - ЛР 12 (Знания и HITL)</title>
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
  margin-bottom: 18px;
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
.lexicon-box {
  padding: 9px 12px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--bg);
  font-size: 13px;
  color: var(--text-main);
  margin-bottom: 12px;
}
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
.card-actions { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 6px; }
.global-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}
.correct-panel {
  display: none;
  margin-top: 14px;
  padding: 14px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--bg);
}
.correct-panel.open { display: block; }
.correct-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 10px;
  margin-top: 10px;
}
.field-label { display: block; font-size: 12.5px; font-weight: 600; color: var(--text-secondary); margin-bottom: 4px; }
.field-input {
  width: 100%;
  padding: 8px 10px;
  font-size: 13.5px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text-main);
}
.search-select { position: relative; }
.dropdown-list {
  display: none;
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  right: 0;
  max-height: 190px;
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  z-index: 25;
}
.dropdown-list.open { display: block; }
.dropdown-item {
  padding: 7px 10px;
  font-size: 13px;
  cursor: pointer;
  color: var(--text-main);
}
.dropdown-item:hover, .dropdown-item.selected {
  background: var(--blue);
  color: var(--white);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.8px;
}
th, td {
  text-align: left;
  padding: 8px 9px;
  border-bottom: 1px solid var(--border);
}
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
      <h1 class="title">ИИ-навигатор Training Territory - ЛР 12</h1>
      <p class="subtitle">Слой предметных знаний (словарь v1.0 + ролевой допуск) и контроль человека (Human-in-the-Loop)</p>
    </div>
    <div id="healthPill" class="health-pill">Проверка сервера...</div>
  </div>

  <div class="card">
    <div class="role-row">
      <span class="role-label">Активная роль:</span>
      <button type="button" class="role-btn active" id="roleClient">Клиент (client)</button>
      <button type="button" class="role-btn" id="roleTrainer">Тренер (trainer)</button>
      <span class="tip" tabindex="0">?<span class="tip-box">Роль влияет и на выдачу кнопок (K1), и на проверку прав при подтверждении перехода в POST /feedback.</span></span>
    </div>

    <form id="queryForm" class="input-row">
      <input id="queryInput" class="query-input" type="text" value="абонемент" placeholder="Введите запрос пользователя...">
      <button type="submit" class="btn-primary">Найти разделы</button>
    </form>

    <div class="presets-caption">Быстрые сценарии для показа на защите:</div>
    <div class="chips" id="presetChips"></div>
  </div>

  <div class="card">
    <div class="section-head">
      <h2 class="section-title">Шаг 1. Подсказки модели и прозрачность источников
        <span class="tip" tabindex="0">?<span class="tip-box">Поле selection_basis показывает, найдена ли карточка по точному слову из train или через допущение словаря синонимов v1.0.</span></span>
      </h2>
    </div>

    <div id="intentBanner" class="banner ok">Загрузка примера...</div>
    <div id="lexiconNotice"></div>
    <div id="suggestionsArea"></div>

    <div class="global-actions">
      <button type="button" class="btn-outline" id="btnRejectAll">Не подходит - открыть штатное меню (reject)</button>
      <button type="button" class="btn-outline" id="btnOpenCorrectManual">Предложить правку эталона вручную (correct)</button>
      <button type="button" class="btn-outline" id="btnForbiddenDemo">Проверить запрет чужого раздела (403)</button>
    </div>

    <div id="correctPanel" class="correct-panel">
      <div class="section-title">Предложить исправление метки для проверки куратором (correct -> pending_review)</div>
      <div class="correct-grid">
        <div>
          <label class="field-label" for="corrRecordId">ID эталона из корпуса</label>
          <input id="corrRecordId" class="field-input" type="text" value="Q012">
        </div>
        <div class="search-select" id="intentDropdownWrap">
          <label class="field-label" for="intentSearchInput">Какой раздел должен быть (поиск)</label>
          <input id="intentSearchInput" class="field-input" type="text" placeholder="Поиск раздела..." autocomplete="off">
          <div id="intentDropdownList" class="dropdown-list"></div>
        </div>
        <div>
          <label class="field-label" for="corrNote">Пояснение пользователя (необязательно)</label>
          <input id="corrNote" class="field-input" type="text" value="хочу видеть рецепты в разделе питания">
        </div>
      </div>
      <div style="margin-top: 10px; display: flex; gap: 8px;">
        <button type="button" class="btn-primary" id="submitCorrectBtn">Отправить на ревизию куратору</button>
        <button type="button" class="btn-outline" id="cancelCorrectBtn">Скрыть</button>
      </div>
    </div>

    <div id="feedbackBanner" style="margin-top: 12px;"></div>

    <details>
      <summary>Показать сырой JSON последнего вызова API</summary>
      <pre id="rawJson">{}</pre>
    </details>
  </div>

  <div class="card">
    <div class="section-head">
      <h2 class="section-title">Шаг 2. Живой журнал обратной связи (runtime/feedback.json)
        <span class="tip" tabindex="0">?<span class="tip-box">События select и reject получают статус recorded, а правки (correct) и эскалации (escalate) попадают в очередь pending_review. Веса модели и файл intents_clean_v2.csv автоматически не меняются.</span></span>
      </h2>
      <span id="logCounters" style="font-size: 13px; color: var(--text-secondary);"></span>
    </div>
    <div style="overflow-x: auto;">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Действие</th>
            <th>Роль</th>
            <th>Эталон (текущая метка)</th>
            <th>Выбор / правка</th>
            <th>Статус проверки</th>
            <th>Модель изменена</th>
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
let selectedProposedIntent = 'nutrition';

const INTENTS = [
  { code: 'nutrition', label: 'Питание (nutrition)' },
  { code: 'schedule', label: 'Расписание (schedule)' },
  { code: 'workout', label: 'Примеры тренировок (workout)' },
  { code: 'progress', label: 'Прогресс и замеры (progress)' },
  { code: 'subscription', label: 'Подписка и оплата (subscription)' },
  { code: 'chat', label: 'Чат с тренером (chat)' },
  { code: 'trainer', label: 'Мой тренер (trainer)' },
  { code: 'clients', label: 'Мои клиенты (clients)' },
  { code: 'settings', label: 'Настройки профиля (settings)' },
  { code: 'support', label: 'Поддержка (support)' },
  { code: 'feedback', label: 'Оставить отзыв (feedback)' },
  { code: 'other', label: 'Вне темы платформы (other)' }
];

const PRESETS = [
  { label: 'Словарь v1.0: «абонемент»', role: 'client', text: 'абонемент' },
  { label: 'Словарь v1.0: «питание и бжу»', role: 'client', text: 'питание и бжу' },
  { label: 'Прямое слово: «цена абонемента»', role: 'client', text: 'цена абонемента' },
  { label: 'Словарь + ролевой фильтр: «подопечные» (клиент)', role: 'client', text: 'подопечные' },
  { label: 'Пример 1 (правка Q012): «как приготовить борщ»', role: 'client', text: 'как приготовить борщ', prefillRecord: 'Q012' },
  { label: 'Пример 2 (эскалация Q234): «рейтинг тренера»', role: 'client', text: 'рейтинг тренера' }
];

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
    if (p.prefillRecord) {
      document.getElementById('corrRecordId').value = p.prefillRecord;
    }
    runIntent(p.text, p.role);
  });
  chipsBox.appendChild(b);
});

const searchInput = document.getElementById('intentSearchInput');
const dropdownList = document.getElementById('intentDropdownList');

function setProposedIntent(code) {
  selectedProposedIntent = code;
  const found = INTENTS.find((i) => i.code === code);
  searchInput.value = found ? found.label : code;
  dropdownList.classList.remove('open');
}

function renderDropdown(filterText) {
  const q = (filterText || '').trim().toLowerCase();
  dropdownList.innerHTML = '';
  const items = INTENTS.filter((i) => i.label.toLowerCase().includes(q) || i.code.includes(q));
  items.forEach((i) => {
    const row = document.createElement('div');
    row.className = 'dropdown-item' + (i.code === selectedProposedIntent ? ' selected' : '');
    row.textContent = i.label;
    row.addEventListener('mousedown', (e) => {
      e.preventDefault();
      setProposedIntent(i.code);
    });
    dropdownList.appendChild(row);
  });
}

searchInput.addEventListener('focus', () => {
  renderDropdown('');
  dropdownList.classList.add('open');
});
searchInput.addEventListener('input', () => {
  renderDropdown(searchInput.value);
  dropdownList.classList.add('open');
});
document.addEventListener('click', (e) => {
  if (!document.getElementById('intentDropdownWrap').contains(e.target)) {
    dropdownList.classList.remove('open');
  }
});
setProposedIntent('nutrition');

document.getElementById('queryForm').addEventListener('submit', (e) => {
  e.preventDefault();
  runIntent(document.getElementById('queryInput').value, currentRole);
});

async function refreshHealthAndLog() {
  const [hr, fr] = await Promise.all([fetch('/health'), fetch('/feedback')]);
  const hd = await hr.json();
  const fd = await fr.json();
  document.getElementById('healthPill').textContent =
    `Модель v${hd.model_version} · Словарь v${hd.lexicon_version} · Данные ${hd.data_version}`;
  document.getElementById('logCounters').textContent =
    `Всего: ${fd.total_events} · Записано (recorded): ${fd.recorded} · На проверке куратора (pending_review): ${fd.pending_review}`;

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
    const targetVal = ev.selected_intent || ev.proposed_intent || '-';
    const cells = [
      ev.event_id,
      ev.action,
      ev.actor_role,
      ev.record_id ? `${ev.record_id} (${ev.current_record_label})` : '-',
      targetVal,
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

async function runIntent(text, role) {
  document.getElementById('feedbackBanner').innerHTML = '';
  const payload = { text, role };
  const r = await fetch('/intent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify(payload)
  });
  const body = await r.json();
  document.getElementById('rawJson').textContent = JSON.stringify({ endpoint: 'POST /intent', http_status: r.status, output: body }, null, 2);

  const banner = document.getElementById('intentBanner');
  const lexBox = document.getElementById('lexiconNotice');
  const area = document.getElementById('suggestionsArea');
  lexBox.innerHTML = '';
  area.innerHTML = '';

  if (r.status !== 200) {
    banner.className = 'banner err';
    banner.textContent = `HTTP ${r.status} · Ошибка контракта (${body.error}): ${body.message}`;
    return;
  }

  lastRequestId = body.request_id;
  if (body.applied_lexicon && body.applied_lexicon.length > 0) {
    const lb = document.createElement('div');
    lb.className = 'lexicon-box';
    const pairs = body.applied_lexicon.map((x) => `«${x.token}» -> «${x.canonical}»`).join(', ');
    lb.textContent = `Сработал словарь предметных знаний (v${body.lexicon_version}): ${pairs}`;
    lexBox.appendChild(lb);
  }

  if (body.status === 'ok') {
    banner.className = 'banner ok';
    banner.textContent = `HTTP 200 · Найдено доступных подсказок: ${body.suggestions.length}. Подтвердите выбор или отправьте обратную связь.`;
    const grid = document.createElement('div');
    grid.className = 'suggestions-grid';
    body.suggestions.forEach((s) => {
      const card = document.createElement('div');
      card.className = 'sug-card';

      const topDiv = document.createElement('div');
      const title = document.createElement('div');
      title.className = 'sug-label';
      title.textContent = `${s.label} (${s.intent})`;

      const route = document.createElement('div');
      route.className = 'sug-route';
      route.textContent = `${s.action} -> ${s.target}`;

      const badges = document.createElement('div');
      badges.className = 'badge-row';
      const bBasis = document.createElement('span');
      bBasis.className = 'badge ' + (s.selection_basis === 'lexicon_normalized' ? 'lex' : 'exact');
      bBasis.textContent = s.selection_basis === 'lexicon_normalized'
        ? 'Допущение словаря (lexicon_normalized)'
        : 'Прямое совпадение train (exact_train_words)';
      const bVer = document.createElement('span');
      bVer.className = 'badge';
      bVer.textContent = `Статус записи: ${s.record_status}`;
      badges.append(bBasis, bVer);

      const m1 = document.createElement('div');
      m1.className = 'sug-meta';
      m1.textContent = `Источник: ${s.matched_query_id} «${s.matched_text}»`;
      const m2 = document.createElement('div');
      m2.className = 'sug-meta';
      m2.textContent = `Сходство (score): ${s.score}`;

      topDiv.append(title, route, badges, m1, m2);

      const actRow = document.createElement('div');
      actRow.className = 'card-actions';

      const btnSel = document.createElement('button');
      btnSel.type = 'button';
      btnSel.className = 'btn-primary';
      btnSel.textContent = 'Подтвердить переход';
      btnSel.addEventListener('click', () => sendFeedback({
        request_id: lastRequestId,
        record_id: s.matched_query_id,
        action: 'select',
        actor_role: currentRole,
        selected_intent: s.intent
      }));

      const btnCorr = document.createElement('button');
      btnCorr.type = 'button';
      btnCorr.className = 'btn-outline';
      btnCorr.textContent = 'Предложить правку';
      btnCorr.addEventListener('click', () => {
        document.getElementById('corrRecordId').value = s.matched_query_id;
        document.getElementById('correctPanel').classList.add('open');
      });

      const btnEsc = document.createElement('button');
      btnEsc.type = 'button';
      btnEsc.className = 'btn-outline';
      btnEsc.textContent = 'На проверку куратору';
      btnEsc.addEventListener('click', () => sendFeedback({
        request_id: lastRequestId,
        record_id: s.matched_query_id,
        action: 'escalate',
        actor_role: currentRole,
        note: 'сомнительное совпадение эталона'
      }));

      actRow.append(btnSel, btnCorr, btnEsc);
      card.append(topDiv, actRow);
      grid.appendChild(card);
    });
    area.appendChild(grid);
  } else {
    banner.className = 'banner warn';
    const mapText = {
      off_topic: `HTTP 200 · Вне темы платформы (off_topic) -> переход к штатному меню (${body.fallback_action})`,
      fallback: `HTTP 200 · Раздел скрыт по роли ${body.role} (fallback) -> переход к штатному меню (${body.fallback_action})`,
      no_match: `HTTP 200 · Слов запроса нет ни в train, ни в словаре (no_match) -> штатное меню (${body.fallback_action})`
    };
    banner.textContent = mapText[body.status] || body.status;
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
  const b = document.createElement('div');
  if (r.status !== 200) {
    b.className = 'banner err';
    b.textContent = `HTTP ${r.status} (${body.error}): ${body.message}`;
  } else if (body.review_status === 'pending_review') {
    b.className = 'banner warn';
    b.textContent = `Событие ${body.event_id}: статус pending_review (передано куратору). Модель НЕ изменена (model_updated = false). Шаг интерфейса: ${body.ui_next_step}.`;
  } else {
    b.className = 'banner ok';
    b.textContent = `Событие ${body.event_id}: статус recorded. Следующий шаг интерфейса: ${body.ui_next_step}.`;
  }
  fbBox.appendChild(b);
  document.getElementById('correctPanel').classList.remove('open');
  await refreshHealthAndLog();
}

document.getElementById('btnRejectAll').addEventListener('click', () => {
  sendFeedback({
    request_id: lastRequestId || 'req-ui-reject',
    action: 'reject',
    actor_role: currentRole,
    note: 'подсказки отклонены пользователем в демо-панели'
  });
});

document.getElementById('btnOpenCorrectManual').addEventListener('click', () => {
  document.getElementById('correctPanel').classList.toggle('open');
});

document.getElementById('cancelCorrectBtn').addEventListener('click', () => {
  document.getElementById('correctPanel').classList.remove('open');
});

document.getElementById('submitCorrectBtn').addEventListener('click', () => {
  sendFeedback({
    request_id: lastRequestId || 'req-ui-correct',
    record_id: document.getElementById('corrRecordId').value.trim(),
    action: 'correct',
    actor_role: currentRole,
    proposed_intent: selectedProposedIntent,
    note: document.getElementById('corrNote').value.trim()
  });
});

document.getElementById('btnForbiddenDemo').addEventListener('click', () => {
  sendFeedback({
    request_id: lastRequestId || 'req-ui-forbidden',
    record_id: 'Q308',
    action: 'select',
    actor_role: 'client',
    selected_intent: 'clients'
  });
});

refreshHealthAndLog().then(() => runIntent('абонемент', 'client'));
</script>
</body>
</html>
'''
