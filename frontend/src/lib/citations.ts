/**
 * The LLM cites sources as "[SOURCE 1]", sometimes grouped ("[SOURCE 1, SOURCE 3]",
 * "[SOURCE 1, 3]", "[SOURCES 1 and 2]"). We turn the answer into blocks of
 * text / bold / citation segments, without ever injecting HTML.
 */

export type Segment =
  { type: 'text'; text: string } | { type: 'bold'; text: string } | { type: 'cite'; ids: number[] };

export type Block =
  { type: 'paragraph'; segments: Segment[] } | { type: 'list'; items: Segment[][] };

const CITATION = /\[\s*SOURCES?\s*\d+(?:\s*(?:,|and|et|&)\s*(?:SOURCES?\s*)?\d+)*\s*\]/gi;

export function parseCitationIds(match: string): number[] {
  const ids = (match.match(/\d+/g) ?? []).map(Number);
  return [...new Set(ids)];
}

function parseBold(text: string): Segment[] {
  const out: Segment[] = [];
  const re = /\*\*(.+?)\*\*/g;
  let last = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > last) out.push({ type: 'text', text: text.slice(last, m.index) });
    out.push({ type: 'bold', text: m[1] ?? '' });
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push({ type: 'text', text: text.slice(last) });
  return out;
}

export function parseInline(text: string): Segment[] {
  const out: Segment[] = [];
  let last = 0;
  for (const m of text.matchAll(CITATION)) {
    if (m.index > last) out.push(...parseBold(text.slice(last, m.index)));
    const ids = parseCitationIds(m[0]);
    const prev = out[out.length - 1];
    // Merge adjacent citations: "[SOURCE 1][SOURCE 3]" -> one group.
    if (prev?.type === 'cite') prev.ids = [...new Set([...prev.ids, ...ids])];
    else out.push({ type: 'cite', ids });
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(...parseBold(text.slice(last)));
  return out.filter((s) => s.type !== 'text' || s.text.length > 0);
}

const LIST_ITEM = /^\s*(?:[-*•]|\d+[.)])\s+/;

/** Splits the answer into paragraphs and bullet lists. */
export function parseAnswer(response: string): Block[] {
  const blocks: Block[] = [];
  const chunks = response.replace(/\r\n/g, '\n').split(/\n\s*\n/);

  for (const chunk of chunks) {
    const lines = chunk.split('\n').filter((l) => l.trim().length > 0);
    if (lines.length === 0) continue;

    let paragraph: string[] = [];
    let list: string[] = [];
    const flushParagraph = () => {
      if (paragraph.length)
        blocks.push({ type: 'paragraph', segments: parseInline(paragraph.join(' ')) });
      paragraph = [];
    };
    const flushList = () => {
      if (list.length) blocks.push({ type: 'list', items: list.map((l) => parseInline(l)) });
      list = [];
    };

    for (const line of lines) {
      if (LIST_ITEM.test(line)) {
        flushParagraph();
        list.push(line.replace(LIST_ITEM, ''));
      } else {
        flushList();
        paragraph.push(line.trim());
      }
    }
    flushParagraph();
    flushList();
  }
  return blocks;
}
