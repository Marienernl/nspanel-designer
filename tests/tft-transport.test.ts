import { expect, test } from 'bun:test';
import { byteRange } from '../designer/tft_transport';

test('TFT transport accepts single bounded byte ranges and rejects invalid requests', () => {
  expect(byteRange(null, 100)).toEqual([0, 99]);
  expect(byteRange('bytes=10-', 100)).toEqual([10, 99]);
  expect(byteRange('bytes=10-20', 100)).toEqual([10, 20]);
  expect(byteRange('bytes=95-150', 100)).toEqual([95, 99]);
  for (const range of ['bytes=-10', 'bytes=100-', 'bytes=20-10', 'bytes=0-1,4-5', 'xbytes=0-1', 'bytes=999999999999999999999-']) {
    expect(byteRange(range, 100)).toBeNull();
  }
  expect(byteRange(null, 0)).toBeNull();
});
