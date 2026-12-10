import RotateLeftIcon from '@mui/icons-material/RotateLeft';
import RotateRightIcon from '@mui/icons-material/RotateRight';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import Stack from '@mui/material/Stack';
import type { Theme } from '@mui/material/styles';
import Typography from '@mui/material/Typography';
import useMediaQuery from '@mui/material/useMediaQuery';
import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import {
  dragCrop, drawRotated, editOf, editPhoto, isNoEdit, loadPhoto, NO_EDIT, rotatedSize, turn, type Edit, type Part,
} from '../utils/photoEdit';

/** Sharp enough on a phone's screen, and small enough to redraw at once. */
const PREVIEW_SIDE = 1600;
/** How far an arrow key moves a handle, as a fraction of the photo. */
const STEP = 0.02;

const HANDLES: { part: Part; label: string; cursor: string }[] = [
  { part: 'nw', label: 'Top left corner', cursor: 'nwse-resize' },
  { part: 'n', label: 'Top edge', cursor: 'ns-resize' },
  { part: 'ne', label: 'Top right corner', cursor: 'nesw-resize' },
  { part: 'e', label: 'Right edge', cursor: 'ew-resize' },
  { part: 'se', label: 'Bottom right corner', cursor: 'nwse-resize' },
  { part: 's', label: 'Bottom edge', cursor: 'ns-resize' },
  { part: 'sw', label: 'Bottom left corner', cursor: 'nesw-resize' },
  { part: 'w', label: 'Left edge', cursor: 'ew-resize' },
];

const ARROWS: Record<string, [number, number]> = {
  ArrowLeft: [-STEP, 0], ArrowRight: [STEP, 0], ArrowUp: [0, -STEP], ArrowDown: [0, STEP],
};

const percent = (fraction: number) => `${fraction * 100}%`;

/** The photo, shrunk to show on screen, so the full one isn't held in memory while editing. */
async function previewOf(file: File) {
  const photo = await loadPhoto(file);
  try {
    const scale = Math.min(1, PREVIEW_SIDE / Math.max(photo.width, photo.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(photo.width * scale));
    canvas.height = Math.max(1, Math.round(photo.height * scale));
    canvas.getContext('2d')?.drawImage(photo, 0, 0, canvas.width, canvas.height);
    return canvas;
  } finally {
    photo.close();
  }
}

interface Props {
  /** A photo just picked or taken, or one already edited here, which is edited again from the original. */
  file: File;
  onDone: (file: File) => void;
  onClose: () => void;
}

/** A dialog for cropping and rotating a photo. Show it only while it's needed. */
export default function PhotoEditor({ file, onDone, onClose }: Props) {
  const fullScreen = useMediaQuery((theme: Theme) => theme.breakpoints.down('sm'));
  const [{ original, edit: start }] = useState(() => editOf(file));
  const [edit, setEdit] = useState<Edit>(start);
  const [preview, setPreview] = useState<HTMLCanvasElement | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const frame = useRef<HTMLDivElement>(null);
  const drag = useRef<{ part: Part; x: number; y: number; edit: Edit; width: number; height: number } | null>(null);

  useEffect(() => {
    let current = true;
    previewOf(original).then(
      (made) => current && setPreview(made),
      () => current && setError("We couldn't open that photo. Try a JPEG, PNG or WebP image."),
    );
    return () => {
      current = false;
    };
  }, [original]);

  useEffect(() => {
    const shown = canvas.current;
    const context = shown?.getContext('2d');
    if (!preview || !shown || !context) return;
    [shown.width, shown.height] = rotatedSize(preview.width, preview.height, edit.rotation);
    drawRotated(context, preview, preview.width, preview.height, edit.rotation);
  }, [preview, edit.rotation]);

  const grab = (part: Part) => (event: PointerEvent<HTMLElement>) => {
    const box = frame.current?.getBoundingClientRect();
    if (!box || busy) return;
    event.preventDefault();
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { part, x: event.clientX, y: event.clientY, edit, width: box.width, height: box.height };
  };
  const follow = (event: PointerEvent<HTMLElement>) => {
    const held = drag.current;
    if (!held) return;
    const crop = dragCrop(held.edit.crop, held.part, (event.clientX - held.x) / held.width, (event.clientY - held.y) / held.height);
    setEdit({ ...held.edit, crop });
  };
  const release = () => {
    drag.current = null;
  };
  const nudge = (part: Part) => (event: KeyboardEvent<HTMLElement>) => {
    const by = ARROWS[event.key];
    if (!by || busy) return;
    event.preventDefault();
    event.stopPropagation();
    setEdit({ ...edit, crop: dragCrop(edit.crop, part, ...by) });
  };

  const save = async () => {
    setBusy(true);
    setError('');
    try {
      onDone(await editPhoto(original, edit));
    } catch {
      setError("We couldn't save the photo. Try again, or choose another.");
      setBusy(false);
    }
  };

  const { crop } = edit;
  return (
    <Dialog open onClose={busy ? undefined : onClose} fullScreen={fullScreen} fullWidth maxWidth="md">
      <DialogTitle>Crop and rotate</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ alignItems: 'center' }}>
          {error && <Alert severity="error" sx={{ alignSelf: 'stretch' }}>{error}</Alert>}
          {!preview && !error && <CircularProgress aria-label="Opening the photo" />}
          {/* Room around the photo for the handles that stick out of it. */}
          <Box sx={{ p: 2.5, display: preview ? 'block' : 'none', maxWidth: '100%' }}>
            <Box ref={frame} sx={{ position: 'relative', lineHeight: 0, width: 'fit-content', maxWidth: '100%' }}>
              <Box
                component="canvas"
                ref={canvas}
                role="img"
                aria-label="The photo"
                sx={{ display: 'block', maxWidth: '100%', maxHeight: fullScreen ? '62dvh' : '60vh', width: 'auto', height: 'auto' }}
              />
              {/* Dims what will be cut off. */}
              <Box sx={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
                <Box
                  sx={{
                    position: 'absolute', left: percent(crop.x), top: percent(crop.y), width: percent(crop.w), height: percent(crop.h),
                    boxShadow: '0 0 0 100vmax rgba(0, 0, 0, 0.55)',
                  }}
                />
              </Box>
              <Box
                role="group"
                aria-label="What to keep. Drag it, or its corners and edges, or use the arrow keys."
                tabIndex={0}
                onPointerDown={grab('move')}
                onPointerMove={follow}
                onPointerUp={release}
                onPointerCancel={release}
                onKeyDown={nudge('move')}
                sx={{
                  position: 'absolute', left: percent(crop.x), top: percent(crop.y), width: percent(crop.w), height: percent(crop.h),
                  outline: '2px solid white', cursor: 'move', touchAction: 'none',
                  '&:focus-visible': { outline: '3px solid', outlineColor: 'primary.main' },
                }}
              >
                {HANDLES.map(({ part, label, cursor }) => (
                  <Box
                    key={part}
                    role="button"
                    aria-label={label}
                    tabIndex={0}
                    onPointerDown={grab(part)}
                    onKeyDown={nudge(part)}
                    sx={{
                      position: 'absolute',
                      left: part.includes('w') ? 0 : part.includes('e') ? '100%' : '50%',
                      top: part.includes('n') ? 0 : part.includes('s') ? '100%' : '50%',
                      // A finger-sized target around a small dot.
                      width: 44, height: 44, transform: 'translate(-50%, -50%)', cursor, touchAction: 'none',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      '&::after': {
                        content: '""', width: 16, height: 16, borderRadius: '50%',
                        bgcolor: 'white', border: '2px solid rgba(0, 0, 0, 0.6)',
                      },
                      '&:focus-visible': { outline: 'none' },
                      '&:focus-visible::after': { bgcolor: 'primary.main' },
                    }}
                  />
                ))}
              </Box>
            </Box>
          </Box>
          <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap', justifyContent: 'center' }}>
            <Button startIcon={<RotateLeftIcon />} disabled={!preview || busy} onClick={() => setEdit(turn(edit, false))}>
              Rotate left
            </Button>
            <Button startIcon={<RotateRightIcon />} disabled={!preview || busy} onClick={() => setEdit(turn(edit, true))}>
              Rotate right
            </Button>
            <Button disabled={!preview || busy || isNoEdit(edit)} onClick={() => setEdit(NO_EDIT)}>Undo all</Button>
          </Stack>
          {preview && (
            <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center' }}>
              Drag the corners or edges to crop.
            </Typography>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>Cancel</Button>
        <Button variant="contained" onClick={save} disabled={!preview || busy}>
          {busy ? 'Saving…' : 'Done'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
