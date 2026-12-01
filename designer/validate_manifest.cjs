// Reuse the exact contract used by Homey and the browser. No device actions.
const fs = require('node:fs');
const {parse} = require('../settings/designManifest.js');
try {
  const manifest = parse(JSON.parse(fs.readFileSync(0, 'utf8')));
  if (manifest.panelId === 'demo') throw Error('Demo designs cannot be deployed.');
  process.stdout.write(JSON.stringify(manifest));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
