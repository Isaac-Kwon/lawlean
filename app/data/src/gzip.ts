// SPDX-License-Identifier: Apache-2.0
// A packed data tree stores every file but export.json and version.json as `<path>.gz` (export.json then says
// "encoding": "gzip").

/**
 * The content of a `.gz` file. The first two bytes decide: a server that sends Content-Encoding: gzip has the
 * browser decompress the body before we see it.
 */
export async function gunzip(bytes: Uint8Array): Promise<Uint8Array> {
  if (bytes[0] !== 0x1f || bytes[1] !== 0x8b) return bytes;
  const stream = new Blob([bytes as BlobPart]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}
