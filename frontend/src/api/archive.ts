import { api } from './client';

export interface School {
  abbr: string;
  name: string;
}

export interface CourseSummary {
  code: string;
  /** Its code before NISER renumbered its courses, or "". */
  formerly: string;
  name: string;
  /** The school's abbreviation. */
  school: string;
  /** Who has taught it, as far as anyone knows. */
  instructors: string[];
  files: number;
}

export interface ArchiveFile {
  id: number;
  name: string;
  description: string;
  /** Its extension, such as "pdf". */
  type: string;
  /** In bytes, or null if the file has gone missing. */
  size: number | null;
  /** Who uploaded it, or "" if they chose not to say or nobody knows. */
  uploader: string;
  url: string;
}

export interface Semester {
  id: number;
  label: string;
  instructor: string;
  files: ArchiveFile[];
}

export interface Course {
  code: string;
  /** Its code before NISER renumbered its courses, or "". */
  formerly: string;
  name: string;
  school: string;
  semesters: Semester[];
}

export interface Comment {
  id: number;
  text: string;
  posted: string;
  author: string;
  mine: boolean;
}

export interface LeaderboardRound {
  id: number;
  name: string;
  start: string;
  /** When the next round started, or null for the current one. */
  end: string | null;
}

export interface Leaderboard {
  /** Newest first. */
  rounds: LeaderboardRound[];
  /** The round shown, or null if none has started. */
  round: number | null;
  /** The top ten, and anyone tied with the tenth. */
  leaders: { rank: number; name: string; uploads: number }[];
  /** Null when logged out. A rank of null means no uploads this round. */
  you: { rank: number | null; uploads: number } | null;
}

export const SEASONS = { FA: 'Fall', SP: 'Spring', SU: 'Summer', WI: 'Winter' } as const;

/** The semester running on a day: spring from January to May, summer in June and July, fall from August. */
export function currentSemester(day = new Date()) {
  const month = day.getMonth() + 1;
  return { sem: month <= 5 ? 'SP' : month <= 7 ? 'SU' : 'FA', year: String(day.getFullYear()) };
}

export const UPLOAD_TYPES =
  '.pdf,.jpg,.jpeg,.png,.webp,.doc,.docx,.odt,.ppt,.pptx,.odp,.xls,.xlsx,.ods,.txt,.md,.tex,.ipynb,.epub,.djvu';

export const FILE_REPORT_REASONS = {
  ma: 'Malicious',
  ur: 'Nothing to do with the course',
  du: 'A duplicate',
  sp: 'Spam',
  oh: 'Something else',
};

export const COMMENT_REPORT_REASONS = {
  ab: 'Abusive',
  ma: 'Malicious',
  ot: 'Off-topic',
  sp: 'Spam',
  oh: 'Something else',
};

const course = (code: string) => `archive/courses/${encodeURIComponent(code)}/`;

export const getCourses = () =>
  api<{ schools: School[]; courses: CourseSummary[] }>('GET', 'archive/courses/');

export const getCourse = (code: string) => api<Course>('GET', course(code));

export const getLeaderboard = (round?: string) =>
  api<Leaderboard>('GET', `archive/leaderboard/${round ? `?round=${encodeURIComponent(round)}` : ''}`);

export const getPopular = () =>
  api<{ label: string; courses: { code: string; name: string }[] }>('GET', 'archive/popular/');

/** Counts towards "Popular with your batch". Never waits, and never fails. */
export function markOpened(file: number) {
  api('POST', `archive/files/${file}/opened/`).catch(() => {});
}

/** Adds a course, which appears at once. */
export const addCourse = (details: { code: string; name: string; school: string }) =>
  api<{ code: string }>('POST', 'archive/courses/', details);

/** Adds a semester of a course, which appears at once. */
export const addSemester = (code: string, details: { sem: string; year: string; instructor: string }) =>
  api<{ id: number }>('POST', `${course(code)}semesters/`, details);

export function uploadFile(
  semester: number,
  details: { name: string; description: string; anonymous: boolean; file: File },
) {
  const form = new FormData();
  for (const [name, value] of Object.entries(details)) {
    form.append(name, typeof value === 'boolean' ? String(value) : value);
  }
  return api<ArchiveFile>('POST', `archive/semesters/${semester}/files/`, form);
}

export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
export const MAX_PAGES = 30;
export const PHOTO_TYPES = '.jpg,.jpeg,.png,.webp';

export const isPhoto = (file: { name: string }) =>
  PHOTO_TYPES.split(',').some((ext) => file.name.toLowerCase().endsWith(ext));

const PHOTO_EXTENSIONS: Record<string, string> = { 'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp' };

/**
 * The file, with a photo's extension if it's a photo whose name lacks one, as a
 * camera's can. Without it the photo wouldn't become a PDF, and the server would refuse it.
 */
export function namedAsPhoto(file: File) {
  const ext = PHOTO_EXTENSIONS[file.type];
  if (isPhoto(file) || !ext) return file;
  return new File([file], `${file.name || 'photo'}${ext}`, { type: file.type, lastModified: file.lastModified });
}

/**
 * What's wrong with these files as one upload, or ''. Photos become a PDF,
 * shrunk first, so only other files are held to the size limit here.
 */
export function uploadProblem(files: { name: string; size: number }[]) {
  if (files.length > 1 && !files.every(isPhoto)) {
    return 'Only photos can be made into one PDF. Add other files one at a time.';
  }
  if (files.length > MAX_PAGES) return `Up to ${MAX_PAGES} photos at a time.`;
  if (files.length === 1 && !isPhoto(files[0]) && files[0].size > MAX_UPLOAD_BYTES) {
    return 'That file is too big. The limit is 50 MB.';
  }
  return '';
}

/** The list with one item moved by a step, if it can be. */
export function move<T>(list: T[], index: number, by: number) {
  const to = index + by;
  if (to < 0 || to >= list.length) return list;
  const moved = [...list];
  [moved[index], moved[to]] = [moved[to], moved[index]];
  return moved;
}

export const getComments = (semester: number) =>
  api<Comment[]>('GET', `archive/semesters/${semester}/comments/`);

export const addComment = (semester: number, text: string) =>
  api<Comment>('POST', `archive/semesters/${semester}/comments/`, { text });

export const deleteComment = (id: number) => api('DELETE', `archive/comments/${id}/`);

export interface ReportDetails {
  reason: string;
  description: string;
}

export const reportFile = (id: number, details: ReportDetails) =>
  api('POST', `archive/files/${id}/report/`, details);

export const reportComment = (id: number, details: ReportDetails) =>
  api('POST', `archive/comments/${id}/report/`, details);

const searchWords = (search: string) => search.toLowerCase().split(/\s+/).filter(Boolean);

/** Courses that have every word of the search in their code, old code, name, school or instructors. */
export function searchCourses(courses: CourseSummary[], search: string, school: string) {
  const words = searchWords(search);
  return courses.filter((each) => {
    const text = `${each.code} ${each.formerly} ${each.name} ${each.school} ${each.instructors.join(' ')}`.toLowerCase();
    return (!school || each.school === school) && words.every((word) => text.includes(word));
  });
}

/**
 * The instructors a search found a course by, when nothing else about the course
 * matches, so that people can see why it is there.
 */
export function matchedInstructors(course: CourseSummary, search: string) {
  const words = searchWords(search);
  const rest = `${course.code} ${course.formerly} ${course.name} ${course.school}`.toLowerCase();
  if (words.length === 0 || words.every((word) => rest.includes(word))) return [];
  return course.instructors.filter((name) => words.some((word) => name.toLowerCase().includes(word)));
}

export function formatSize(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
