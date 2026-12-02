"""Reading a calendar file (.ics), the file any calendar app exports. Deck s4-w15-d5, card read-ics.

An .ics file is plain text: one NAME:value per line, and each event sits between BEGIN:VEVENT and END:VEVENT.

    BEGIN:VEVENT
    DTSTART;TZID=Europe/London:20261117T090000     <- when it starts: 17 Nov 2026, 09:00
    SUMMARY:Dentist                                <- its title
    END:VEVENT

A start that ends in Z is in UTC. This reader keeps every time as it is written, which is right for a calendar
exported in your own time zone. Week 16 turns times into your time zone properly.
"""


def unfold(text):
    """Done for you. A long line in an .ics file is folded: it goes on in the next line, which starts with a space
    (or a tab). This glues every folded line back on, so each item is one line again."""
    lines = []
    for line in text.splitlines():
        if line[:1] in (" ", "\t") and lines:
            lines[-1] = lines[-1] + line[1:]
        else:
            lines.append(line)
    return lines


def read_events(text):
    """Every event in the .ics text, in file order, as a dict like {"start": "20261117T090000", "title": "Dentist"}."""
    events = []
    current = None
    for line in unfold(text):
        name, _, value = line.partition(":")
        name = name.split(";", 1)[0]  # drop TZID=... / VALUE=DATE extras
        if name == "BEGIN" and value == "VEVENT":
            current = {}
        elif name == "END" and value == "VEVENT":
            if current is not None:
                events.append(current)
            current = None
        elif current is not None:
            if name == "DTSTART":
                current["start"] = value.strip()
            elif name == "SUMMARY":
                title = value.replace("\\,", ",").replace("\\;", ";").replace("\\n", "\n")
                current["title"] = title.strip()
    return events


def events_on(events, day):
    """Done for you. The events on one day ("2026-11-17"), sorted by start time."""
    want = day.replace("-", "")
    return sorted((e for e in events if e.get("start", "").startswith(want)), key=lambda e: e["start"])


def clock(start):
    """Done for you. "20261117T090000" gives "09:00"; an all-day event ("20261117") gives "all day"."""
    if "T" not in start:
        return "all day"
    time = start.split("T")[1]
    return time[0:2] + ":" + time[2:4]