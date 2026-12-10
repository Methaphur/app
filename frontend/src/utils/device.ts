/**
 * Phones and tablets, which have a camera app that a file input can open.
 * Computers ignore "capture", so there a camera button would only open the file picker.
 */
export const HAS_CAMERA_APP = window.matchMedia('(pointer: coarse)').matches;
