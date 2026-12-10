import AddIcon from '@mui/icons-material/Add';
import Button from '@mui/material/Button';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link } from 'react-router-dom';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import FileList from './FileList';
import { useCourse } from './useCourse';

export default function CoursePage() {
  const { course, path, error, refetch } = useCourse();

  return (
    <Stack spacing={2.5}>
      <BackLink to="/archive">Archive</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!course && !error && <Skeleton variant="rounded" height={320} />}
      {course && (
        <>
          <div>
            <Typography variant="h1">{course.code} {course.name}</Typography>
            <Typography color="text.secondary">
              {[course.school, course.formerly && `Formerly ${course.formerly}`].filter(Boolean).join(' · ')}
            </Typography>
          </div>

          {/* At the top, as the semester people add is usually the newest. */}
          <Button variant="outlined" startIcon={<AddIcon />} component={Link} to={`${path}/add`} sx={{ alignSelf: 'start' }}>
            Add a semester
          </Button>

          {course.semesters.length === 0 && <Typography>Nobody has added anything for this course yet.</Typography>}

          {course.semesters.map((semester) => (
            <Paper key={semester.id} variant="outlined" component="section">
              <Stack direction="row" sx={{ p: 2, pb: 1, gap: 2, justifyContent: 'space-between', alignItems: 'start' }}>
                <div>
                  <Typography variant="h2">{semester.label}</Typography>
                  {semester.instructor && (
                    <Typography variant="body2" color="text.secondary">{semester.instructor}</Typography>
                  )}
                </div>
                <Button size="small" component={Link} to={`${path}/${semester.id}`} sx={{ flexShrink: 0 }}>
                  Add or discuss
                </Button>
              </Stack>
              {semester.files.length > 0
                ? <FileList files={semester.files} />
                : <Typography color="text.secondary" sx={{ px: 2, pb: 2 }}>No files yet</Typography>}
            </Paper>
          ))}
        </>
      )}
    </Stack>
  );
}
