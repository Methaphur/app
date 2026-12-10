import { describe, expect, it } from 'vitest';
import { currentSemester, formatSize, matchedInstructors, move, namedAsPhoto, searchCourses, uploadProblem } from './archive';

const courses = [
  { code: 'M101', formerly: '', name: 'Mathematics I', school: 'SMS', instructors: ['Anil Kumar'], files: 3 },
  { code: 'PHY101', formerly: 'P101', name: 'Physics I', school: 'SPS', instructors: ['Ritu Sen', 'S. Mishra'], files: 0 },
];
const search = (text: string, school = '') => searchCourses(courses, text, school).map(({ code }) => code);

describe('searchCourses', () => {
  it('finds courses by code or name, whatever the case', () => {
    expect(search('m101')).toEqual(['M101']);
    expect(search('PHYS')).toEqual(['PHY101']);
    expect(search('101')).toEqual(['M101', 'PHY101']);
  });

  it('finds a renumbered course by its old code', () => {
    expect(search('p101')).toEqual(['PHY101']);
  });

  it('needs every word, in any order', () => {
    expect(search('i physics')).toEqual(['PHY101']);
    expect(search('physics m101')).toEqual([]);
  });

  it('finds courses by who taught them', () => {
    expect(search('ritu')).toEqual(['PHY101']);
    expect(search('kumar math')).toEqual(['M101']);
  });

  it('narrows by school', () => {
    expect(search('', 'SMS')).toEqual(['M101']);
    expect(search('  ')).toEqual(['M101', 'PHY101']);
  });
});

describe('matchedInstructors', () => {
  it('names the instructors a course was found by', () => {
    expect(matchedInstructors(courses[1], 'mishra')).toEqual(['S. Mishra']);
    expect(matchedInstructors(courses[0], 'kumar math')).toEqual(['Anil Kumar']);
  });

  it('names nobody when the course matches without them', () => {
    expect(matchedInstructors(courses[1], 'physics')).toEqual([]);
    expect(matchedInstructors(courses[1], '')).toEqual([]);
  });
});

describe('formatSize', () => {
  it('is short', () => {
    expect([300, 150_000, 5_400_000].map(formatSize)).toEqual(['1 KB', '146 KB', '5.1 MB']);
  });
});

describe('uploadProblem', () => {
  const file = (name: string, size = 1000) => ({ name, size });

  it('takes one file of any kind, or several photos', () => {
    expect(uploadProblem([file('notes.pdf')])).toBe('');
    expect(uploadProblem([file('1.JPG'), file('2.jpeg'), file('3.png'), file('4.webp')])).toBe('');
  });

  it('only makes photos into one PDF', () => {
    expect(uploadProblem([file('1.jpg'), file('2.pdf')])).toMatch(/Only photos/);
  });

  it('has a limit on pages and size', () => {
    expect(uploadProblem(Array.from({ length: 31 }, (_, n) => file(`${n}.jpg`)))).toMatch(/Up to 30/);
    expect(uploadProblem([file('big.pdf', 51 * 1024 * 1024)])).toMatch(/That file is too big/);
  });

  it("doesn't hold photos to the size limit, as they're shrunk first", () => {
    expect(uploadProblem([file('1.jpg', 30 * 1024 * 1024), file('2.jpg', 30 * 1024 * 1024)])).toBe('');
    expect(uploadProblem([file('huge.png', 60 * 1024 * 1024)])).toBe('');
  });
});

describe('move', () => {
  it('swaps with a neighbour, and stays put at the ends', () => {
    expect(move(['a', 'b', 'c'], 0, 1)).toEqual(['b', 'a', 'c']);
    expect(move(['a', 'b', 'c'], 2, -1)).toEqual(['a', 'c', 'b']);
    expect(move(['a', 'b', 'c'], 0, -1)).toEqual(['a', 'b', 'c']);
    expect(move(['a', 'b', 'c'], 2, 1)).toEqual(['a', 'b', 'c']);
  });
});

describe('currentSemester', () => {
  it('is spring until May, summer in June and July, then fall', () => {
    const on = (month: number) => currentSemester(new Date(2027, month - 1, 15));
    expect([1, 5, 6, 7, 8, 12].map((month) => on(month).sem)).toEqual(['SP', 'SP', 'SU', 'SU', 'FA', 'FA']);
    expect(on(3).year).toBe('2027');
  });
});

describe('namedAsPhoto', () => {
  const file = (name: string, type: string) => new File(['x'], name, { type });

  it('gives a camera photo without an extension one', () => {
    expect(namedAsPhoto(file('1702034', 'image/jpeg')).name).toBe('1702034.jpg');
    expect(namedAsPhoto(file('', 'image/png')).name).toBe('photo.png');
  });

  it('leaves everything else alone', () => {
    for (const each of [file('page.JPG', 'image/jpeg'), file('notes.pdf', 'application/pdf'), file('shot.heic', 'image/heic')]) {
      expect(namedAsPhoto(each)).toBe(each);
    }
  });
});
