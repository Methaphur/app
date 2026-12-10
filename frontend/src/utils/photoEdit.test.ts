import { describe, expect, it } from 'vitest';
import { cropPixels, dragCrop, isNoEdit, MIN_CROP, NO_EDIT, rotatedSize, turn, WHOLE, type Crop } from './photoEdit';

const near = (crop: Crop, expected: Crop) => {
  for (const key of ['x', 'y', 'w', 'h'] as const) expect(crop[key]).toBeCloseTo(expected[key]);
};

describe('turn', () => {
  const crop = { x: 0.1, y: 0.2, w: 0.3, h: 0.4 };

  it('turns the crop with the photo, so it covers the same part', () => {
    const right = turn({ rotation: 0, crop }, true);
    expect(right.rotation).toBe(90);
    // The top left of the crop is now its top right.
    near(right.crop, { x: 0.4, y: 0.1, w: 0.4, h: 0.3 });
    const left = turn({ rotation: 0, crop }, false);
    expect(left.rotation).toBe(270);
    near(left.crop, { x: 0.2, y: 0.6, w: 0.4, h: 0.3 });
  });

  it('comes back to where it started', () => {
    let edit = { rotation: 0 as const, crop };
    let turned = turn(edit, true);
    for (let i = 0; i < 3; i++) turned = turn(turned, true);
    expect(turned.rotation).toBe(0);
    near(turned.crop, crop);
    near(turn(turn(edit, true), false).crop, crop);
    edit = { rotation: 0, crop: WHOLE };
    expect(isNoEdit(turn(turn(edit, false), true))).toBe(true);
  });
});

describe('dragCrop', () => {
  const crop = { x: 0.2, y: 0.2, w: 0.5, h: 0.5 };

  it('moves the box without leaving the photo', () => {
    near(dragCrop(crop, 'move', 0.1, -0.1), { x: 0.3, y: 0.1, w: 0.5, h: 0.5 });
    near(dragCrop(crop, 'move', 1, -1), { x: 0.5, y: 0, w: 0.5, h: 0.5 });
  });

  it('moves only the sides a handle holds', () => {
    near(dragCrop(crop, 'nw', -0.1, -0.1), { x: 0.1, y: 0.1, w: 0.6, h: 0.6 });
    near(dragCrop(crop, 'e', 0.1, 0.3), { x: 0.2, y: 0.2, w: 0.6, h: 0.5 });
    near(dragCrop(crop, 'se', 1, 1), { x: 0.2, y: 0.2, w: 0.8, h: 0.8 });
  });

  it("doesn't let the box shrink to nothing or turn inside out", () => {
    near(dragCrop(crop, 'w', 0.9, 0), { x: 0.7 - MIN_CROP, y: 0.2, w: MIN_CROP, h: 0.5 });
    near(dragCrop(crop, 'n', 0, 0.9), { x: 0.2, y: 0.7 - MIN_CROP, w: 0.5, h: MIN_CROP });
  });
});

describe('sizes', () => {
  it('swaps width and height for a quarter turn', () => {
    expect(rotatedSize(400, 300, 90)).toEqual([300, 400]);
    expect(rotatedSize(400, 300, 180)).toEqual([400, 300]);
  });

  it('gives the crop in whole pixels inside the photo', () => {
    expect(cropPixels({ x: 0.25, y: 0.5, w: 0.5, h: 0.5 }, 400, 300)).toEqual({ x: 100, y: 150, width: 200, height: 150 });
    expect(cropPixels(WHOLE, 7, 3)).toEqual({ x: 0, y: 0, width: 7, height: 3 });
    expect(cropPixels({ x: 0.999, y: 0, w: 0.001, h: 1 }, 10, 10)).toEqual({ x: 9, y: 0, width: 1, height: 10 });
  });

  it('knows an edit that changes nothing', () => {
    expect(isNoEdit(NO_EDIT)).toBe(true);
    expect(isNoEdit({ rotation: 180, crop: WHOLE })).toBe(false);
  });
});
