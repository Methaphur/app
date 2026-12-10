import Box from '@mui/material/Box';
import ButtonBase from '@mui/material/ButtonBase';
import { alpha, type Theme } from '@mui/material/styles';
import Typography from '@mui/material/Typography';
import type { ClubEvent, Period } from '../../api/events';
import { formatDayName, monthGrid, monthOf } from '../../utils/dates';
import { byDay, periodColour, periodOn } from './calendar';

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
// More than this many on a day shows as a plus.
const MOST_DOTS = 3;

interface Props {
  month: string;
  events: ClubEvent[];
  periods: Period[];
  today: string;
  selected: string | null;
  onSelect: (day: string) => void;
}

export default function MonthCalendar({ month, events, periods, today, selected, onSelect }: Props) {
  const days = byDay(events);
  return (
    <Box role="grid" aria-label="Calendar" sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(0, 1fr))', gap: 0.5 }}>
      <Box role="row" sx={{ display: 'contents' }}>
        {WEEKDAYS.map((name) => (
          <Typography key={name} role="columnheader" variant="caption" color="text.secondary" sx={{ textAlign: 'center' }}>
            {name}
          </Typography>
        ))}
      </Box>
      {monthGrid(month).map((week) => (
        <Box key={week[0]} role="row" sx={{ display: 'contents' }}>
          {week.map((day) => {
            const on = (days.get(day) ?? []).filter((event) => !event.cancelled);
            const period = periodOn(periods, day);
            const isSelected = day === selected;
            const label = [formatDayName(day), on.length === 1 ? '1 event' : `${on.length} events`, period?.name]
              .filter(Boolean).join(', ');
            return (
              <ButtonBase
                key={day}
                role="gridcell"
                aria-label={label}
                aria-selected={isSelected}
                aria-current={day === today ? 'date' : undefined}
                onClick={() => onSelect(day)}
                sx={(theme: Theme) => ({
                  flexDirection: 'column',
                  justifyContent: 'start',
                  gap: 0.5,
                  minHeight: 56,
                  py: 0.75,
                  borderRadius: 1,
                  border: 2,
                  borderColor: isSelected ? 'primary.main' : 'transparent',
                  bgcolor: period ? alpha(theme.palette[periodColour(period)].main, 0.18) : undefined,
                  opacity: monthOf(day) === month ? 1 : 0.45,
                })}
              >
                <Typography
                  component="span"
                  variant="body2"
                  sx={{
                    width: 26,
                    lineHeight: '26px',
                    borderRadius: '50%',
                    textAlign: 'center',
                    fontWeight: day === today ? 700 : 400,
                    bgcolor: day === today ? 'primary.main' : undefined,
                    color: day === today ? 'primary.contrastText' : undefined,
                  }}
                >
                  {Number(day.slice(8))}
                </Typography>
                <Box aria-hidden sx={{ display: 'flex', gap: '3px', alignItems: 'center', height: 8 }}>
                  {on.slice(0, MOST_DOTS).map((event) => (
                    <Box
                      key={event.id}
                      sx={{ width: 6, height: 6, borderRadius: '50%', bgcolor: event.interested ? 'primary.main' : 'text.secondary' }}
                    />
                  ))}
                  {on.length > MOST_DOTS && <Typography variant="caption" sx={{ fontSize: 10, lineHeight: 1 }}>+</Typography>}
                </Box>
              </ButtonBase>
            );
          })}
        </Box>
      ))}
    </Box>
  );
}
