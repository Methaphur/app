/**
 * Cropping and rotating a photo in the browser, before it's sent. Phones'
 * photos often take in more than they should, or lie on their side.
 */

/** Part of a photo, as fractions of its width and height, after it's rotated. */
export interface Crop {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Quarter turns clockwise, in degrees. */
export type Rotation = 0 | 90 | 180 | 270;

export interface Edit {
  rotation: Rotation;
  crop: Crop;
}

/** What a handle of the crop box moves: a corner, a side, or the whole box. */
export type Part = 'move' | 'n' | 's' | 'e' | 'w' | 'nw' | 'ne' | 'sw' | 'se';

export const WHOLE: Crop = { x: 0, y: 0, w: 1, h: 1 };
export const NO_EDIT: Edit = { rotation: 0, crop: WHOLE };
/** The smallest crop, so that the box stays big enough to grab. */
export const MIN_CROP = 0.05;
/** Plenty for any use of a photo here, as the server shrinks them further. */
const MAX_SIDE = 3000;
const QUALITY = 0.9;

const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

export const isWhole = ({ x, y, w, h }: Crop) => x <= 0 && y <= 0 && w >= 1 && h >= 1;
export const isNoEdit = (edit: Edit) => edit.rotation === 0 && isWhole(edit.crop);

/** The photo turned a quarter, and the crop turned with it, so it covers the same part. */
export function turn({ rotation, crop: { x, y, w, h } }: Edit, clockwise: boolean): Edit {
  return clockwise
    ? { rotation: ((rotation + 90) % 360) as Rotation, crop: { x: 1 - (y + h), y: x, w: h, h: w } }
    : { rotation: ((rotation + 270) % 360) as Rotation, crop: { x: y, y: 1 - (x + w), w: h, h: w } };
}

/** The crop after a handle is dragged by a fraction of the photo, kept inside it. */
export function dragCrop(crop: Crop, part: Part, dx: number, dy: number): Crop {
  if (part === 'move') {
    return { ...crop, x: clamp(crop.x + dx, 0, 1 - crop.w), y: clamp(crop.y + dy, 0, 1 - crop.h) };
  }
  let [left, top, right, bottom] = [crop.x, crop.y, crop.x + crop.w, crop.y + crop.h];
  if (part.includes('w')) left = clamp(left + dx, 0, right - MIN_CROP);
  if (part.includes('e')) right = clamp(right + dx, left + MIN_CROP, 1);
  if (part.includes('n')) top = clamp(top + dy, 0, bottom - MIN_CROP);
  if (part.includes('s')) bottom = clamp(bottom + dy, top + MIN_CROP, 1);
  return { x: left, y: top, w: right - left, h: bottom - top };
}

/** The width and height of a photo once it's rotated. */
export const rotatedSize = (width: number, height: number, rotation: Rotation) =>
  rotation % 180 ? [height, width] : [width, height];

/** The crop in whole pixels of a photo this size, at least one across. */
export function cropPixels({ x, y, w, h }: Crop, width: number, height: number) {
  const left = clamp(Math.round(x * width), 0, width - 1);
  const top = clamp(Math.round(y * height), 0, height - 1);
  return {
    x: left,
    y: top,
    width: clamp(Math.round((x + w) * width), left + 1, width) - left,
    height: clamp(Math.round((y + h) * height), top + 1, height) - top,
  };
}

/** A photo, the right way up, using the note phones keep of which way up it goes. */
export const loadPhoto = (file: Blob) =>
  createImageBitmap(file, { imageOrientation: 'from-image' }).catch(() => createImageBitmap(file));

/** Draws a picture of this size rotated, with its top left at the canvas's origin. */
export function drawRotated(
  context: CanvasRenderingContext2D, picture: CanvasImageSource, width: number, height: number, rotation: Rotation,
) {
  const [across, down] = rotatedSize(width, height, rotation);
  context.translate(across / 2, down / 2);
  context.rotate((rotation * Math.PI) / 180);
  context.drawImage(picture, -width / 2, -height / 2, width, height);
}

/** The photo each edited photo was made from, and how, so that it can be edited again from the start. */
const edits = new WeakMap<File, { original: File; edit: Edit }>();

export const editOf = (file: File) => edits.get(file) ?? { original: file, edit: NO_EDIT };

/**
 * The original photo cropped and rotated. PNGs stay PNGs, keeping any see-through parts;
 * anything else becomes a JPEG.
 */
export async function editPhoto(original: File, edit: Edit): Promise<File> {
  if (isNoEdit(edit)) return original;
  const png = original.type === 'image/png';
  const photo = await loadPhoto(original);
  let blob: Blob | null;
  try {
    const [across, down] = rotatedSize(photo.width, photo.height, edit.rotation);
    const area = cropPixels(edit.crop, across, down);
    const scale = Math.min(1, MAX_SIDE / Math.max(area.width, area.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(area.width * scale));
    canvas.height = Math.max(1, Math.round(area.height * scale));
    const context = canvas.getContext('2d');
    if (!context) throw new Error('No canvas');
    if (!png) {
      context.fillStyle = 'white';
      context.fillRect(0, 0, canvas.width, canvas.height);
    }
    context.scale(scale, scale);
    context.translate(-area.x, -area.y);
    drawRotated(context, photo, photo.width, photo.height, edit.rotation);
    blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, png ? 'image/png' : 'image/jpeg', QUALITY));
  } finally {
    photo.close();
  }
  if (!blob) throw new Error('No image');
  const name = `${original.name.replace(/\.[^.]*$/, '') || 'photo'}${png ? '.png' : '.jpg'}`;
  const file = new File([blob], name, { type: blob.type, lastModified: Date.now() });
  edits.set(file, { original, edit });
  return file;
}
