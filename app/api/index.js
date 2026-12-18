const app = require('../server');

module.exports = async (req, res) => {
  try {
    await app.ready;
  } catch (e) {
    console.error('init failed:', e.message);
  }
  return app(req, res);
};
