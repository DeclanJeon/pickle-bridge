/**
 * Pickle Bridge — 구글 시트 + Apps Script HTTP API  (pickle-bridge 가 자동 생성)
 *
 * PC(터미널/에이전트)가 이 웹앱으로 작업을 넣고, 폰의 피클(Pickle)이 같은 시트에서
 * 작업을 집어가 결과를 채우는 왕복 다리. PC 쪽에는 구글 인증이 필요 없다.
 *
 * 설치: pickle setup 이 이 파일을 만들어 주고 안내까지 출력한다.
 *   1) 구글 시트 생성 → 탭 이름 "Tasks", 1행 헤더:
 *      Id | Task | Status | Category | Reply | Result | CreatedAt
 *      (헤더가 없으면 스크립트가 첫 요청 때 자동으로 만든다)
 *   2) 확장 프로그램 > Apps Script 에 이 파일 전체를 붙여넣는다.
 *   3) 배포 > 새 배포 > 유형 "웹 앱"
 *      - 다음 사용자로 실행: 나 / 액세스 권한: 모든 사용자
 *   4) .../exec URL 을 pickle 에 붙여넣는다.
 */

const TOKEN = '{{TOKEN}}';
const SHEET_NAME = 'Tasks';
const HEADERS = ['Id', 'Task', 'Status', 'Category', 'Reply', 'Result', 'CreatedAt'];

function doGet(e) {
  const p = (e && e.parameter) || {};
  if (String(p.token || '') !== TOKEN) return json({ ok: false, error: 'unauthorized' });

  const action = String(p.action || 'list');
  try {
    if (action === 'add') return json({ ok: true, row: addTask(p) });
    if (action === 'list') return json({ ok: true, rows: listTasks(p) });
    if (action === 'get') return json({ ok: true, row: getTask(p.id) });
    if (action === 'cancel') return json({ ok: true, row: setStatus(p.id, 'failed', 'PC에서 취소') });
    if (action === 'ping') return json({ ok: true, pong: true, sheet: SHEET_NAME });
    return json({ ok: false, error: 'unknown action: ' + action });
  } catch (err) {
    return json({ ok: false, error: String(err) });
  }
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  if (e && e.postData && e.postData.contents) {
    try {
      const body = JSON.parse(e.postData.contents);
      Object.keys(body).forEach(function (k) { p[k] = body[k]; });
    } catch (ignore) {}
  }
  return doGet({ parameter: p });
}

function sheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    sh.appendRow(HEADERS);
  }
  if (sh.getLastRow() === 0) sh.appendRow(HEADERS);
  return sh;
}

function addTask(p) {
  const sh = sheet();
  const task = String(p.task || '').trim();
  if (!task) throw new Error('task is required');
  const id = Utilities.getUuid().slice(0, 8);
  const now = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd HH:mm:ss');
  sh.appendRow([id, task, 'pending', String(p.category || 'task'), '', '', now]);
  return getTask(id);
}

function listTasks(p) {
  const sh = sheet();
  const last = sh.getLastRow();
  if (last < 2) return [];
  const limit = Math.max(1, Math.min(200, Number(p.limit || 20)));
  const rows = sh.getRange(2, 1, last - 1, HEADERS.length).getValues();
  const out = [];
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (!String(r[0]).trim() && !String(r[1]).trim()) continue;
    out.push({ row: i + 2, id: r[0], task: r[1], status: r[2], category: r[3], reply: r[4], result: r[5], createdAt: r[6] });
  }
  out.reverse();
  return out.slice(0, limit);
}

function getTask(id) {
  if (!id) throw new Error('id is required');
  const sh = sheet();
  const last = sh.getLastRow();
  if (last < 2) return null;
  const rows = sh.getRange(2, 1, last - 1, HEADERS.length).getValues();
  for (let i = 0; i < rows.length; i++) {
    if (String(rows[i][0]).trim() === String(id).trim()) {
      const r = rows[i];
      return { row: i + 2, id: r[0], task: r[1], status: r[2], category: r[3], reply: r[4], result: r[5], createdAt: r[6] };
    }
  }
  return null;
}

function setStatus(id, status, reply) {
  const found = getTask(id);
  if (!found) throw new Error('id not found: ' + id);
  const sh = sheet();
  sh.getRange(found.row, 3).setValue(status);
  if (reply) sh.getRange(found.row, 5).setValue(reply);
  return getTask(id);
}

function json(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
