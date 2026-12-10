import DocumentIcon from '@mui/icons-material/DescriptionOutlined';
import FlagIcon from '@mui/icons-material/FlagOutlined';
import ImageIcon from '@mui/icons-material/ImageOutlined';
import PdfIcon from '@mui/icons-material/PictureAsPdfOutlined';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import { useState } from 'react';
import { FILE_REPORT_REASONS, formatSize, markOpened, reportFile, type ArchiveFile } from '../../api/archive';
import { serverUrl } from '../../api/client';
import ReportDialog from './ReportDialog';

function icon(type: string) {
  if (type === 'pdf') return <PdfIcon />;
  if (['jpg', 'jpeg', 'png', 'webp'].includes(type)) return <ImageIcon />;
  return <DocumentIcon />;
}

export default function FileList({ files }: { files: ArchiveFile[] }) {
  const [reporting, setReporting] = useState<ArchiveFile | null>(null);

  return (
    <>
      <List disablePadding>
        {files.map((file) => {
          const size = file.size === null ? 'Missing' : formatSize(file.size);
          return (
            <ListItem
              key={file.id}
              disablePadding
              secondaryAction={
                <IconButton edge="end" size="small" aria-label={`Report ${file.name}`} onClick={() => setReporting(file)}>
                  <FlagIcon fontSize="small" />
                </IconButton>
              }
            >
              <ListItemButton
                component="a"
                href={serverUrl(file.url)}
                target="_blank"
                rel="noreferrer"
                disabled={file.size === null}
                onClick={() => markOpened(file.id)}
              >
                <ListItemIcon sx={{ minWidth: 40 }}>{icon(file.type)}</ListItemIcon>
                <ListItemText
                  primary={file.name}
                  secondary={[
                    file.type.toUpperCase(),
                    size,
                    file.uploader && `Uploaded by ${file.uploader}`,
                    file.description,
                  ].filter(Boolean).join(' · ')}
                  sx={{ overflowWrap: 'anywhere' }}
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>
      {reporting && (
        <ReportDialog
          title={`Report "${reporting.name}"`}
          reasons={FILE_REPORT_REASONS}
          send={(details) => reportFile(reporting.id, details)}
          onClose={() => setReporting(null)}
        />
      )}
    </>
  );
}
