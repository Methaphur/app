import { describe, expect, it } from 'vitest';
import { makePdf } from './photoPdf';

const fakeJpeg = (size: number) => Uint8Array.from({ length: size }, (_, i) => (i * 7) % 256);
const latin1 = (bytes: Uint8Array) => Array.from(bytes, (byte) => String.fromCharCode(byte)).join('');

describe('makePdf', () => {
  const pdf = latin1(makePdf([
    { jpeg: fakeJpeg(500), width: 1500, height: 2000 },
    { jpeg: fakeJpeg(300), width: 2000, height: 1000 },
  ]));

  it('is a PDF with a page for each photo, in order', () => {
    expect(pdf.startsWith('%PDF-1.4\n')).toBe(true);
    expect(pdf).toContain('/Kids [3 0 R 6 0 R] /Count 2');
    expect(pdf.trimEnd().endsWith('%%EOF')).toBe(true);
  });

  it('sizes pages like A4, the right way round', () => {
    expect(pdf).toContain('/MediaBox [0 0 631.5 842]');
    expect(pdf).toContain('/MediaBox [0 0 842 421]');
  });

  it('puts the JPEGs in as they are', () => {
    expect(pdf).toContain(`/Length 500 >>\nstream\n${latin1(fakeJpeg(500))}\nendstream`);
    expect(pdf).toContain('/Width 2000 /Height 1000');
  });

  it('says where each object starts, to the byte', () => {
    const xref = Number(pdf.match(/startxref\n(\d+)/)![1]);
    expect(pdf.slice(xref, xref + 5)).toBe('xref\n');
    const entries = pdf.slice(xref).split('\n').filter((line) => / 00000 n $/.test(line));
    expect(entries).toHaveLength(8);
    entries.forEach((entry, index) => {
      const at = Number(entry.slice(0, 10));
      expect(pdf.startsWith(`${index + 1} 0 obj\n`, at)).toBe(true);
    });
    expect(pdf).toContain('/Size 9 /Root 1 0 R');
  });
});
