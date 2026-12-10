/**
 * Photos of a paper's pages, made into one PDF in the browser, so a paper is
 * one file in the archive, and every paper opens the same way. Each photo is shrunk first, so that even a long
 * paper is a small upload, and the server has no work to do.
 */

/** Long enough to read small print once a page is zoomed in. */
const PAGE_SIDE = 2000;
const QUALITY = 0.8;
/** A4's long side, in points, so that pages print at a sensible size. */
const PAGE_POINTS = 842;

export interface Page {
  /** A baseline JPEG, with three colour channels, as a canvas makes. */
  jpeg: Uint8Array;
  width: number;
  height: number;
}

const text = (value: string) => new TextEncoder().encode(value);
const points = (value: number) => String(Math.round(value * 100) / 100);

/** A PDF with each JPEG as a page of its own. The JPEGs go in as they are. */
export function makePdf(pages: Page[]): Uint8Array {
  const parts: Uint8Array[] = [];
  const offsets: number[] = [];
  let length = 0;
  const add = (part: Uint8Array) => {
    parts.push(part);
    length += part.length;
  };
  const object = (number: number, ...body: (string | Uint8Array)[]) => {
    offsets[number] = length;
    add(text(`${number} 0 obj\n`));
    for (const piece of body) add(typeof piece === 'string' ? text(piece) : piece);
    add(text('\nendobj\n'));
  };

  // The binary comment tells programs the file isn't plain text.
  add(text('%PDF-1.4\n%âãÏÓ\n'));
  // Objects: 1 catalog, 2 page list, then a page, its image and its drawing for each.
  const pageNumber = (index: number) => 3 + index * 3;
  object(1, '<< /Type /Catalog /Pages 2 0 R >>');
  object(2, `<< /Type /Pages /Kids [${pages.map((_, i) => `${pageNumber(i)} 0 R`).join(' ')}] /Count ${pages.length} >>`);
  pages.forEach(({ jpeg, width, height }, index) => {
    const number = pageNumber(index);
    const scale = PAGE_POINTS / Math.max(width, height);
    const [w, h] = [points(width * scale), points(height * scale)];
    const draw = `q ${w} 0 0 ${h} 0 0 cm /Photo Do Q`;
    object(number, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${w} ${h}] `
      + `/Resources << /XObject << /Photo ${number + 1} 0 R >> >> /Contents ${number + 2} 0 R >>`);
    object(number + 1, `<< /Type /XObject /Subtype /Image /Width ${width} /Height ${height} `
      + `/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>\nstream\n`,
    jpeg, '\nendstream');
    object(number + 2, `<< /Length ${draw.length} >>\nstream\n${draw}\nendstream`);
  });

  const count = offsets.length;
  const xref = length;
  add(text(`xref\n0 ${count}\n0000000000 65535 f \n`));
  for (let number = 1; number < count; number++) add(text(`${String(offsets[number]).padStart(10, '0')} 00000 n \n`));
  add(text(`trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`));

  const pdf = new Uint8Array(length);
  let at = 0;
  for (const part of parts) {
    pdf.set(part, at);
    at += part.length;
  }
  return pdf;
}

/** A photo, the right way up, at most PAGE_SIDE across, as a JPEG with nothing else from the file. */
export async function photoToPage(file: Blob): Promise<Page> {
  // Browsers turn it upright, using the note phones keep of which way up it goes.
  const photo = await createImageBitmap(file, { imageOrientation: 'from-image' }).catch(() => createImageBitmap(file));
  try {
    const scale = Math.min(1, PAGE_SIDE / Math.max(photo.width, photo.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(photo.width * scale);
    canvas.height = Math.round(photo.height * scale);
    const context = canvas.getContext('2d');
    if (!context) throw new Error('No canvas');
    // Transparent parts become white.
    context.fillStyle = 'white';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(photo, 0, 0, canvas.width, canvas.height);
    const jpeg = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', QUALITY));
    if (!jpeg) throw new Error('No JPEG');
    return { jpeg: new Uint8Array(await jpeg.arrayBuffer()), width: canvas.width, height: canvas.height };
  } finally {
    photo.close();
  }
}

/** One PDF of the photos, in order. One at a time, so that a phone's memory holds a single photo. */
export async function photosToPdf(files: File[], progress: (done: number) => void = () => {}) {
  const pages: Page[] = [];
  for (const [index, file] of files.entries()) {
    try {
      pages.push(await photoToPage(file));
    } catch {
      const which = files.length > 1 ? `Page ${index + 1}: we` : 'We';
      throw new Error(`${which} couldn't read that photo. Try a JPEG, PNG or WebP image.`);
    }
    progress(index + 1);
  }
  return new File([makePdf(pages)], 'pages.pdf', { type: 'application/pdf' });
}
