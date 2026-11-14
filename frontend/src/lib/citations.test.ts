import { describe, expect, it } from 'vitest';
import { parseAnswer, parseCitationIds, parseInline } from './citations';

describe('parseCitationIds', () => {
  it.each([
    ['[SOURCE 1]', [1]],
    ['[SOURCE 1, SOURCE 3]', [1, 3]],
    ['[SOURCE 1, 3]', [1, 3]],
    ['[SOURCES 2 and 4]', [2, 4]],
    ['[source 2, 2]', [2]],
  ])('reads %s', (input, expected) => {
    expect(parseCitationIds(input)).toEqual(expected);
  });
});

describe('parseInline', () => {
  it('turns citations into cite segments and keeps the text around them', () => {
    expect(parseInline('Talk to users [SOURCE 1]. Then charge [SOURCE 2].')).toEqual([
      { type: 'text', text: 'Talk to users ' },
      { type: 'cite', ids: [1] },
      { type: 'text', text: '. Then charge ' },
      { type: 'cite', ids: [2] },
      { type: 'text', text: '.' },
    ]);
  });

  it('merges adjacent citations into one group', () => {
    expect(parseInline('Ask [SOURCE 1][SOURCE 3] [SOURCE 4]')).toEqual([
      { type: 'text', text: 'Ask ' },
      { type: 'cite', ids: [1, 3] },
      { type: 'text', text: ' ' },
      { type: 'cite', ids: [4] },
    ]);
  });

  it('handles bold text without producing HTML', () => {
    expect(parseInline('**Key point** <b>not html</b>')).toEqual([
      { type: 'bold', text: 'Key point' },
      { type: 'text', text: ' <b>not html</b>' },
    ]);
  });
});

describe('parseAnswer', () => {
  it('splits paragraphs and bullet lists', () => {
    const blocks = parseAnswer('Intro line.\n\n- first [SOURCE 1]\n- second\n\nOutro.');
    expect(blocks.map((b) => b.type)).toEqual(['paragraph', 'list', 'paragraph']);
    const list = blocks[1];
    expect(list?.type === 'list' && list.items).toHaveLength(2);
  });

  it('joins wrapped lines of the same paragraph', () => {
    expect(parseAnswer('one\ntwo')).toEqual([
      { type: 'paragraph', segments: [{ type: 'text', text: 'one two' }] },
    ]);
  });
});
