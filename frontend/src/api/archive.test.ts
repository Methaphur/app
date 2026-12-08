import { describe, expect, it } from 'vitest';
import { formatSize, searchCourses } from './archive';

const courses = [
  { code: 'M101', name: 'Mathematics I', school: 'SMS', files: 3 },
  { code: 'P101', name: 'Physics I', school: 'SPS', files: 0 },
];
const search = (text: string, school = '') => searchCourses(courses, text, school).map(({ code }) => code);

describe('searchCourses', () => {
  it('finds courses by code or name, whatever the case', () => {
    expect(search('m101')).toEqual(['M101']);
    expect(search('PHYS')).toEqual(['P101']);
    expect(search('101')).toEqual(['M101', 'P101']);
  });

  it('needs every word, in any order', () => {
    expect(search('i physics')).toEqual(['P101']);
    expect(search('physics m101')).toEqual([]);
  });

  it('narrows by school', () => {
    expect(search('', 'SMS')).toEqual(['M101']);
    expect(search('  ')).toEqual(['M101', 'P101']);
  });
});

describe('formatSize', () => {
  it('is short', () => {
    expect([300, 150_000, 5_400_000].map(formatSize)).toEqual(['1 KB', '146 KB', '5.1 MB']);
  });
});
