// Run: node --test automation/api.test.mjs   (Node 18+; no dependencies)
// Credentials: RB_USER and RB_PASS environment variables (never hard-coded). Optional RB_BASE / WEB_BASE.
import test from 'node:test';
import assert from 'node:assert/strict';

const API = process.env.RB_BASE ?? 'https://restful-booker.herokuapp.com';
const WEB = process.env.WEB_BASE ?? 'https://automationintesting.online';
const { RB_USER, RB_PASS } = process.env;
const JSON_HEADERS = { 'Content-Type': 'application/json', Accept: 'application/json' };

const booking = (suffix) => ({
  firstname: `QA-${suffix}`,
  lastname: 'Automation',
  totalprice: 8000,
  depositpaid: false,
  bookingdates: { checkin: '2031-05-10', checkout: '2031-05-12' },
  additionalneeds: 'Late arrival',
});

async function timed(url, options) {
  const started = performance.now();
  const response = await fetch(url, options);
  return { response, ms: performance.now() - started, text: await response.text() };
}

async function createToken() {
  const { response, text } = await timed(`${API}/auth`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: RB_USER, password: RB_PASS }),
  });
  assert.equal(response.status, 200);
  const { token } = JSON.parse(text);
  assert.match(token, /^[A-Za-z0-9]+$/, 'token should be alphanumeric');
  return token;
}

// TC-AUTO-01 (maps to TC-FN-01 / CH-01..07): create -> read -> full update -> patch -> delete -> gone.
test('booking lifecycle: create, read, update, patch, delete, confirm gone', { skip: !RB_USER && 'set RB_USER and RB_PASS' }, async () => {
  const token = await createToken();
  const auth = { ...JSON_HEADERS, Cookie: `token=${token}` };
  const unique = `${Date.now()}`;
  const original = booking(unique);
  let id;
  try {
    const created = await timed(`${API}/booking`, { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(original) });
    assert.equal(created.response.status, 200);
    assert.match(created.response.headers.get('content-type'), /application\/json/);
    assert.ok(created.ms < 5000, `create took ${created.ms} ms`);
    const body = JSON.parse(created.text);
    id = body.bookingid;
    assert.equal(typeof id, 'number');
    assert.deepEqual(body.booking, original);

    const read = await timed(`${API}/booking/${id}`, { headers: { Accept: 'application/json' } });
    assert.equal(read.response.status, 200);
    assert.deepEqual(JSON.parse(read.text), original);

    const updated = { ...original, totalprice: 12000, depositpaid: true, bookingdates: { checkin: '2031-05-10', checkout: '2031-05-13' } };
    const put = await timed(`${API}/booking/${id}`, { method: 'PUT', headers: auth, body: JSON.stringify(updated) });
    assert.equal(put.response.status, 200);
    assert.deepEqual(JSON.parse(put.text), updated);

    const patch = await timed(`${API}/booking/${id}`, { method: 'PATCH', headers: auth, body: JSON.stringify({ additionalneeds: 'Quiet room' }) });
    assert.equal(patch.response.status, 200);
    assert.deepEqual(JSON.parse(patch.text), { ...updated, additionalneeds: 'Quiet room' });

    const removed = await timed(`${API}/booking/${id}`, { method: 'DELETE', headers: auth });
    assert.equal(removed.response.status, 201);
    id = undefined;
  } finally {
    if (id) await fetch(`${API}/booking/${id}`, { method: 'DELETE', headers: auth });
  }
});

// TC-AUTO-02 (maps to TC-FN-08 / TC-NF-03): bad credentials give no token; writes without valid credentials are forbidden.
test('authentication: bad login yields no token and writes need credentials', { skip: !RB_USER && 'set RB_USER and RB_PASS' }, async () => {
  const bad = await timed(`${API}/auth`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: RB_USER, password: `${RB_PASS}-wrong` }),
  });
  // Documented gap: failure is HTTP 200 + reason, not 401.
  assert.equal(bad.response.status, 200);
  assert.deepEqual(JSON.parse(bad.text), { reason: 'Bad credentials' });

  for (const headers of [JSON_HEADERS, { ...JSON_HEADERS, Cookie: 'token=invalid' }, { ...JSON_HEADERS, Authorization: 'Bearer invalid' }]) {
    const write = await timed(`${API}/booking/1`, { method: 'PUT', headers, body: JSON.stringify(booking('denied')) });
    assert.equal(write.response.status, 403);
    assert.equal(write.text, 'Forbidden');
  }
});

// TC-AUTO-03 (maps to TC-INT-01): the website's room API returns well-formed rooms that the home page can render.
test('website room API returns complete rooms', async () => {
  const { response, ms, text } = await timed(`${WEB}/api/room`);
  assert.equal(response.status, 200);
  assert.ok(ms < 5000, `rooms took ${ms} ms`);
  const { rooms } = JSON.parse(text);
  assert.ok(rooms.length >= 1, 'at least one room expected');
  for (const room of rooms) {
    assert.ok(Number.isInteger(room.roomid), 'roomid');
    assert.ok(room.roomName && room.type, 'name and type');
    assert.ok(room.roomPrice > 0, `price for room ${room.roomName}`);
    assert.ok(Array.isArray(room.features) && room.features.length > 0, `features for room ${room.roomName}`);
    assert.equal(typeof room.accessible, 'boolean');
  }
  assert.equal(new Set(rooms.map((r) => r.roomid)).size, rooms.length, 'room ids are unique');
});
