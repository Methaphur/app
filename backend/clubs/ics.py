"""
Calendars in the iCalendar format (RFC 5545), which calendar apps read. Written
by hand, as it's only a few lines of text.
"""

from datetime import timezone as dt_timezone

from django.utils import timezone

# The longest a line can be, in bytes.
LINE = 75


def escape(text):
    return (
        text.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
        .replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\\n')
    )


def fold(line):
    """Long lines go on over the next, which start with a space. Never in the middle of a character."""
    data, parts = line.encode(), []
    while len(data) > (LINE if not parts else LINE - 1):
        cut = LINE if not parts else LINE - 1
        while data[cut] & 0xC0 == 0x80:
            cut -= 1
        parts.append(data[:cut])
        data = data[cut:]
    parts.append(data)
    return b'\r\n '.join(parts).decode()


def utc(moment):
    return moment.astimezone(dt_timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def calendar(name, events, page):
    """A calendar of `events`. `page(event)` is where the app shows one."""
    lines = [
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//NISER App//Events//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
        f'X-WR-CALNAME:{escape(name)}',
        # How often apps that subscribe should look again.
        'REFRESH-INTERVAL;VALUE=DURATION:PT6H', 'X-PUBLISHED-TTL:PT6H',
    ]
    now = utc(timezone.now())
    for event in events:
        about = '\n\n'.join(part for part in (event.description, event.link, f'{event.club.name}. {page(event)}') if part)
        lines += [
            'BEGIN:VEVENT',
            f'UID:event-{event.pk}@niser-app',
            f'DTSTAMP:{now}',
            # Tells apps that have it already that it has changed.
            f'SEQUENCE:{event.sequence}',
            f'DTSTART:{utc(event.start)}',
            f'DTEND:{utc(event.end)}',
            f'SUMMARY:{escape(event.title)}',
            f'LOCATION:{escape(event.where)}',
            f'DESCRIPTION:{escape(about)}',
            f'CATEGORIES:{escape(event.category)}',
            f'URL:{page(event)}',
            # So that apps take cancelled events off.
            f"STATUS:{'CANCELLED' if event.cancelled else 'CONFIRMED'}",
            'END:VEVENT',
        ]
    lines.append('END:VCALENDAR')
    return ''.join(f'{fold(line)}\r\n' for line in lines)
