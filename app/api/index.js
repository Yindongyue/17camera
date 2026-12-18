const { app, init } = require('../server');

let ready = null;
let active = null;

function wantsDetail(req) {
  if (!req) return false;
  if (String((req.query && req.query.__probe) || '') === 'yiqi') return true;
  return String(req.headers['x-yiqi-probe'] || '') === 'yiqi';
}

function fail(res, req, tag, err) {
  if (!res || res.headersSent || res.writableEnded) return;
  res.statusCode = 500;
  res.setHeader('Content-Type', 'text/plain; charset=utf-8');
  const head = `${tag}\n`;
  const body = wantsDetail(req) && err ? String(err.stack || err.message || err) : 'internal error\n';
  res.end(head + body);
}

/* 临时诊断：把函数级崩溃暴露出来，定位后移除。 */
process.on('uncaughtException', (err) => {
  console.error('uncaughtException:', err);
  fail(active && active.res, active && active.req, 'UNCAUGHT', err);
});
process.on('unhandledRejection', (err) => {
  console.error('unhandledRejection:', err);
  fail(active && active.res, active && active.req, 'UNHANDLED_REJECTION', err);
});

module.exports = async (req, res) => {
  active = { req, res };
  if (!ready) {
    ready = init().catch((err) => {
      ready = null;
      throw err;
    });
  }
  try {
    await ready;
  } catch (e) {
    console.error('init failed:', e);
    return fail(res, req, 'INIT_FAILED', e);
  }
  try {
    return app(req, res);
  } catch (e) {
    console.error('app threw:', e);
    return fail(res, req, 'APP_THREW', e);
  }
};
