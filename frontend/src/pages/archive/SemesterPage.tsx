import Button from '@mui/material/Button';
import Paper from '@mui/material/Paper';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import { Link, useLocation, useParams } from 'react-router-dom';
import BackLink from '../../components/BackLink';
import LoadError from '../../components/LoadError';
import { useAuthStore } from '../../datastore/authStore';
import Comments from './Comments';
import FileList from './FileList';
import UploadForm from './UploadForm';
import { useCourse } from './useCourse';

export default function SemesterPage() {
  const { pathname } = useLocation();
  const loggedIn = useAuthStore((state) => state.session !== null);
  const { course, path, error, refetch } = useCourse();
  const { semester: id } = useParams();
  const semester = course?.semesters.find((each) => String(each.id) === id);

  return (
    <Stack spacing={3}>
      <BackLink to={path}>{course?.code ?? 'Course'}</BackLink>
      {error && <LoadError message={error} onRetry={refetch} />}
      {!course && !error && <Skeleton variant="rounded" height={320} />}
      {course && !semester && <Typography>That semester isn't in the archive.</Typography>}
      {course && semester && (
        <>
          <div>
            <Typography variant="h1">{course.code}, {semester.label}</Typography>
            <Typography color="text.secondary">{[course.name, semester.instructor].filter(Boolean).join(' · ')}</Typography>
          </div>

          {semester.files.length > 0
            ? <Paper variant="outlined"><FileList files={semester.files} /></Paper>
            : <Typography color="text.secondary">No files yet</Typography>}

          {loggedIn ? (
            <UploadForm semester={semester.id} onUploaded={refetch} />
          ) : (
            <Stack spacing={1} sx={{ alignItems: 'start' }}>
              <Typography>Log in to add files and comments.</Typography>
              <Button variant="contained" component={Link} to="/login" state={{ from: pathname }}>Log in</Button>
            </Stack>
          )}

          <Comments semester={semester.id} />
        </>
      )}
    </Stack>
  );
}
