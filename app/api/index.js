const app = require('../server');
const init = app.initServer;

let ready = null;

module.exports = async (req, res) => {
  if (!ready) {
    ready = init().catch((err) => {
      ready = null;
      throw err;
    });
  }
  try {
    await ready;
  } catch (e) {
    console.error('init failed:', e.message);
  }
  return app(req, res);
};
