/**
 * Splits a heading into words and the spaces between them, for the word-by-word rise.
 * A word is only ever cut where the text has a breaking space, so Hausa, Yoruba and Igbo letters keep
 * their marks and hooks (ṣ ẹ ọ́ ụ ɗ ƙ, precomposed or with combining marks), and hyphenated words stay
 * whole. No-break spaces (U+00A0, U+2007, U+202F) do not separate words. Joining the pieces gives the
 * input back. Plain string rules, no locale data: the server and the browser always agree.
 */
export type Piece = { text: string; space: boolean };

const BREAKING_SPACES = /([ \t\n\r\f  -  -  　]+)/;

export function splitWords(text: string): Piece[] {
  const pieces: Piece[] = [];
  text.split(BREAKING_SPACES).forEach((chunk, i) => {
    // split() with a capture group alternates: word, space, word, ...
    if (chunk) pieces.push({ text: chunk, space: i % 2 === 1 });
  });
  return pieces;
}

/** True for strings made only of printable ASCII, the only text allowed to animate letter by letter. */
export function isAsciiCode(text: string): boolean {
  return /^[\x21-\x7e]+$/.test(text);
}
