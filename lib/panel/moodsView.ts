import { DashboardConfig, capKey } from '../config';
import { Lang, formatNumber, t } from '../i18n';
import { pad2, truncate } from './text';

export interface TilePictures { off: number; on: number }

// Use the original icon + two-line label components; no TFT or event changes.
export function buildMoodsProps(config: DashboardConfig, states: boolean[], lang: Lang, pics: TilePictures | null, values: ReadonlyMap<string, unknown> = new Map()): Record<string, string> {
  const p: Record<string, string> = { 'moods.title.txt': t(lang, 'moods') };
  config.moods.forEach((tile, i) => {
    const n = pad2(i + 1);
    p[`moods.i${n}.txt`] = tile?.icon ?? '';
    if (tile?.type === 'value') {
      const value = values.get(capKey(tile.deviceId, tile.capability));
      let text = '…';
      if (typeof value === 'number' && Number.isFinite(value * tile.scale)) {
        text = formatNumber(value * tile.scale, tile.decimals, lang) + tile.unit;
      } else if (typeof value === 'boolean') text = t(lang, value ? 'on' : 'off');
      else if (typeof value === 'string') text = value.replace(/[\u0000-\u001f\u007f]/g, ' ');
      const label = truncate(tile.label.replace(/[\u0000-\u001f\u007f]/g, ' '), 10);
      p[`moods.l${n}.txt`] = [label, truncate(text, 10)].filter(Boolean).join('\n');
    } else p[`moods.l${n}.txt`] = tile?.label ?? '';
    if (pics) {
      const pic = String(tile && tile.type !== 'value' && states[i] ? pics.on : pics.off);
      p[`moods.i${n}.picc`] = pic;
      p[`moods.l${n}.picc`] = pic;
    }
  });
  return p;
}
