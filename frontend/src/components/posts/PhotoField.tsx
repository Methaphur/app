import CropIcon from '@mui/icons-material/CropRotate';
import CameraIcon from '@mui/icons-material/PhotoCameraOutlined';
import PhotoIcon from '@mui/icons-material/ImageOutlined';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import FormHelperText from '@mui/material/FormHelperText';
import Stack from '@mui/material/Stack';
import { useEffect, useState, type ChangeEvent } from 'react';
import { serverUrl } from '../../api/client';
import { HAS_CAMERA_APP } from '../../utils/device';
import PhotoEditor from '../PhotoEditor';

/** A new photo, the path of the one there already, or none. */
export type Photo = File | string | null;

interface Props {
  value: Photo;
  onChange: (photo: Photo) => void;
  error?: string;
  optional?: boolean;
}

function Picker({ label, icon, capture, onPick }: { label: string; icon: JSX.Element; capture?: boolean; onPick: (file: File) => void }) {
  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) onPick(file);
    // So that picking the same file again still counts.
    event.target.value = '';
  };
  return (
    <Button variant="outlined" component="label" startIcon={icon}>
      {label}
      <Box
        component="input"
        type="file"
        // Opening the camera in the Android app takes exactly "image/*". Otherwise
        // name the types, so that iPhones convert their photos to one of them.
        accept={capture ? 'image/*' : 'image/jpeg,image/png,image/webp'}
        capture={capture ? 'environment' : undefined}
        onChange={handleChange}
        // Hidden from sight, but still reachable with a keyboard.
        sx={{ position: 'absolute', inset: 0, opacity: 0, width: '100%', cursor: 'pointer', '&::file-selector-button': { cursor: 'pointer' } }}
      />
    </Button>
  );
}

export default function PhotoField({ value, onChange, error, optional = false }: Props) {
  const [preview, setPreview] = useState<string | null>(null);
  // Only a new photo can be edited, as one already posted is on the server.
  const [editing, setEditing] = useState(false);
  useEffect(() => {
    if (!(value instanceof File)) {
      setPreview(value && serverUrl(value));
      return;
    }
    const url = URL.createObjectURL(value);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [value]);

  const hint = optional ? 'A photo helps, but you can leave it out' : 'Add a photo';
  return (
    <Stack spacing={1} role="group" aria-label="Photo">
      {preview && (
        <Box
          component="img"
          src={preview}
          alt="The photo you chose"
          sx={{ width: '100%', maxHeight: 280, objectFit: 'contain', borderRadius: 1, bgcolor: 'action.hover' }}
        />
      )}
      <Stack direction="row" useFlexGap sx={{ gap: 1, flexWrap: 'wrap' }}>
        {HAS_CAMERA_APP && <Picker label="Take a photo" icon={<CameraIcon />} capture onPick={onChange} />}
        <Picker label={value ? 'Choose another photo' : 'Choose a photo'} icon={<PhotoIcon />} onPick={onChange} />
        {value instanceof File && <Button startIcon={<CropIcon />} onClick={() => setEditing(true)}>Crop or rotate</Button>}
        {value && optional && <Button color="error" onClick={() => onChange(null)}>Remove</Button>}
      </Stack>
      {(error || !value) && <FormHelperText error={Boolean(error)}>{error ?? hint}</FormHelperText>}
      {editing && value instanceof File && (
        <PhotoEditor
          file={value}
          onDone={(edited) => {
            onChange(edited);
            setEditing(false);
          }}
          onClose={() => setEditing(false)}
        />
      )}
    </Stack>
  );
}
