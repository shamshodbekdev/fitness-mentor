/**
 * Unicode-safe display names (mirrors backend `app/core/names.py`).
 *
 * Telegram names can be styled math letters (𝙎𝙝𝙖𝙢), emoji with ZWJ joins, flags or invisible
 * fillers. `str[0]`, `charAt` or `slice` split surrogate pairs and render U+FFFD, so everything
 * here works on grapheme clusters.
 */

// Hangul fillers, braille blank, Mongolian vowel separator: render as nothing.
const INVISIBLE = /[\u115F\u1160\u3164\uFFA0\u2800\u180E]/gu
// Controls, unpaired surrogates, private use, unassigned and the replacement character.
const DROP = /[\p{Cc}\p{Cs}\p{Co}\p{Cn}\uFFFD]/gu
// Format characters except ZWJ (emoji sequences) and tag characters (subdivision flags).
const FORMAT = /(?![\u200D\u{E0020}-\u{E007F}])\p{Cf}/gu
const LETTER = /^\p{L}/u

type Segmenter = { segment(s: string): Iterable<{ segment: string }> }

let segmenter: Segmenter | null | undefined
function getSegmenter(): Segmenter | null {
  if (segmenter === undefined) {
    const Ctor = (Intl as unknown as { Segmenter?: new (l?: string, o?: object) => Segmenter })
      .Segmenter
    segmenter = Ctor ? new Ctor(undefined, { granularity: 'grapheme' }) : null
  }
  return segmenter
}

/** User-perceived characters; falls back to code points (never UTF-16 units). */
export function graphemes(text: string): string[] {
  const seg = getSegmenter()
  return seg ? Array.from(seg.segment(text), (s) => s.segment) : Array.from(text)
}

/** NFKC (𝙎 → S, Ｊ → J), drop control/invisible characters, collapse whitespace. */
export function normalizeName(name: string | null | undefined): string {
  if (!name) return ''
  return name
    .normalize('NFKC')
    .replace(INVISIBLE, ' ')
    .replace(DROP, '')
    .replace(FORMAT, '')
    .replace(/\s+/gu, ' ')
    .trim()
}

function firstLetter(word: string): string {
  return graphemes(word).find((g) => LETTER.test(g)) ?? ''
}

/** Up to two initials (first and last word), letters only. '' means: show the user icon. */
export function initialsOf(name: string | null | undefined): string {
  const letters = normalizeName(name).split(' ').map(firstLetter).filter(Boolean)
  if (letters.length === 0) return ''
  const picked = letters.length === 1 ? letters : [letters[0], letters[letters.length - 1]]
  return picked.join('').toLocaleUpperCase()
}

/** Shorten to `max` grapheme clusters with an ellipsis, never splitting one. */
export function shortName(text: string | null | undefined, max: number): string {
  const value = text ?? ''
  const parts = graphemes(value)
  if (parts.length <= max) return value
  return (
    parts
      .slice(0, Math.max(max - 1, 0))
      .join('')
      .trimEnd() + '…'
  )
}

/** Name for "Hello, {name}": normalized, and only if a letter survives. */
export function greetingName(name: string | null | undefined): string {
  const n = normalizeName(name)
  return /\p{L}/u.test(n) ? shortName(n, 24) : ''
}
