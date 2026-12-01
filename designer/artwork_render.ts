// Bridge to Tim's original fitted layout and HTML renderer. No source files are rewritten.
import { PAGES, PICTURES, COLORS, FONT_SPECS } from '../design/layout';
import { renderPage } from '../design/render';
import mdi from '../design/mdi-codepoints.json';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

if (process.argv[2] === 'layout') {
  console.log(JSON.stringify({ pages: PAGES, pictures: PICTURES, colors: COLORS, fonts: FONT_SPECS, mdi }));
} else if (process.argv[2] === 'render') {
  const { page, variant, mode = 'bg', fontBase } = JSON.parse(await Bun.stdin.text());
  const fontDir = fontBase ?? pathToFileURL(resolve(import.meta.dir, '../design/fonts')).href;
  console.log(renderPage(page, mode, fontDir, variant));
} else {
  throw new Error('Expected layout or render');
}
