// The entry for make.fun's "sum up 27 November's world news in one image" bounty.
//
// Shape: the page is drawn by generator.py (Pillow, offline, during the build) and
// shipped as entry.png at the repository root. This file is the graded program: it
// checks that image against the competition's guardrails and copies it untouched to
// /output/entry.png. The judge sees exactly the bytes copied, so nothing here is
// allowed to re-encode, resize or recompress -- a program that redraws the page at
// run time would also have to be deterministic, and a redraw that drifts by one
// pixel is a different entry than the one that was reviewed.
//
// The checks below are the competition's own limits, enforced here before the copy
// rather than discovered by the gate afterwards:
//   * a PNG or a JPEG, told apart by its first bytes (the name stays entry.png);
//   * at most 1 MiB (1048576 bytes);
//   * at most 1024 by 1024 pixels.
// Each one exits 1 with the number that broke it, because a silent copy of an
// oversized image costs a submission.
//
// Run it outside the grader's container with:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const MAX_BYTES = 1048576;
const MAX_EDGE = 1024;
const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

const source = new URL('./entry.png', import.meta.url);
let image: Buffer;
try {
  image = readFileSync(source);
} catch (err) {
  // a bare readFileSync of an absent entry.png dies in node's own ENOENT trace,
  // which says nothing about what the build forgot to ship
  console.error('entry.png: %s', (err as Error).message);
  process.exit(1);
}

// The gate reads the first bytes, not the extension, so the file is classified
// here the same way and a mislabelled image is caught before it is copied.
function classify(bytes: Buffer): string {
  if (bytes.length >= 8 && PNG_MAGIC.every((b, i) => bytes[i] === b)) return 'png';
  if (bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) {
    return 'jpeg';
  }
  return 'unknown';
}

function dimensions(bytes: Buffer, kind: string): [number, number] {
  if (kind === 'png') {
    // IHDR is the first chunk: length, "IHDR", then width and height as
    // big-endian 32-bit integers.
    if (bytes.toString('ascii', 12, 16) !== 'IHDR') {
      console.error('entry.png: no IHDR chunk at offset 12');
      process.exit(1);
    }
    return [bytes.readUInt32BE(16), bytes.readUInt32BE(20)];
  }
  // JPEG: walk the marker segments until a start-of-frame names the size.
  for (let i = 2; i + 4 < bytes.length; ) {
    if (bytes[i] !== 0xff) { i++; continue; }
    const marker = bytes[i + 1];
    const sof = (marker >= 0xc0 && marker <= 0xcf) && marker !== 0xc4 &&
                marker !== 0xc8 && marker !== 0xcc;
    if (sof) return [bytes.readUInt16BE(i + 7), bytes.readUInt16BE(i + 5)];
    i += 2 + bytes.readUInt16BE(i + 2);
  }
  console.error('entry.png: no start-of-frame marker in the jpeg');
  process.exit(1);
}

const kind = classify(image);
if (kind === 'unknown') {
  console.error('entry.png: not a PNG or a JPEG (first bytes: %s)',
                image.subarray(0, 4).toString('hex'));
  process.exit(1);
}
if (image.length > MAX_BYTES) {
  console.error('entry.png: %d bytes, over the %d byte cap', image.length, MAX_BYTES);
  process.exit(1);
}

// Magic, size and IHDR all pass on a file that was cut off mid-write, and the
// judge then sees a torn image rather than an error. A PNG ends at its IEND
// chunk; a JPEG ends at an EOI marker. Both are looked for in the tail, so a
// stray 0xd9 inside entropy-coded data cannot satisfy the jpeg case.
function looksTruncated(bytes: Buffer, what: string): boolean {
  const tail = bytes.subarray(Math.max(0, bytes.length - 1024));
  return what === 'png'
    ? tail.indexOf('IEND', 0, 'ascii') === -1
    : !(tail.includes(0xff) && tail[tail.length - 1] === 0xd9);
}
if (looksTruncated(image, kind)) {
  console.error('entry.png: %s data does not end at its closing marker ' +
                '(truncated write?)', kind);
  process.exit(1);
}

const [width, height] = dimensions(image, kind);
if (width > MAX_EDGE || height > MAX_EDGE || width === 0 || height === 0) {
  console.error('entry.png: %dx%d, over the %d pixel cap', width, height, MAX_EDGE);
  process.exit(1);
}

const out = join(process.env.MAKEFUN_OUTPUT_DIR ?? '/output', 'entry.png');
writeFileSync(out, image);
console.log('%s %dx%d %d bytes -> %s', kind, width, height, image.length, out);
