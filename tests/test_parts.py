"""The server's parts on their own: the .ics reader (TODO 3), the folder check (TODO 4) and paging (TODO 5)."""
from friday_mcp import files, ics

ICS = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
       "BEGIN:VEVENT\r\nDTSTART;TZID=Europe/London:20261117T090000\r\nSUMMARY:Dentist\\, then school\r\nEND:VEVENT\r\n"
       "BEGIN:VEVENT\r\nDTSTART;VALUE=DATE:20261118\r\nSUMMARY:A very long title that a calendar app\r\n  folds onto the next line\r\nEND:VEVENT\r\n"
       "END:VCALENDAR\r\n")


def test_read_events_finds_each_start_and_title():
    events = ics.read_events(ICS)
    assert events == [
        {"start": "20261117T090000", "title": "Dentist, then school"},
        {"start": "20261118", "title": "A very long title that a calendar app folds onto the next line"},
    ], f"TODO 3: two events, with the extras after ; dropped from the name, \\, turned into a comma and the folded line glued back. Got {events!r}"
    assert ics.clock(events[0]["start"]) == "09:00" and ics.clock(events[1]["start"]) == "all day"


def test_inside_keeps_every_path_in_the_folder(tmp_path):
    folder = tmp_path / "notes"
    (folder / "school").mkdir(parents=True)
    (folder / "school" / "maths.txt").write_text("x", encoding="utf-8")
    full = files.inside(folder, "school/maths.txt")
    assert full == (folder / "school" / "maths.txt").resolve(), f"TODO 4: a file inside the folder gives its full path, got {full!r}"
    for bad in ["../secrets.txt", "/etc/passwd", "a/../../b", "school/../../notes2/x.txt"]:
        assert files.inside(folder, bad) is None, f"TODO 4: {bad!r} leaves the folder, so inside() must return None"


def test_search_gives_ten_at_a_time_and_a_cursor(tmp_path):
    for i in range(23):
        (tmp_path / f"essay-{i:02d}.txt").write_text("x", encoding="utf-8")
    (tmp_path / "shopping.txt").write_text("x", encoding="utf-8")
    first = files.search(tmp_path, "ESSAY")
    assert first == ([f"essay-{i:02d}.txt" for i in range(10)], 10), f"TODO 5: the first ten matches and cursor 10, got {first!r}"
    assert files.search(tmp_path, "essay", 20) == (["essay-20.txt", "essay-21.txt", "essay-22.txt"], None), "TODO 5: the last page has no next cursor"
    assert files.search(tmp_path, "nothing-like-this") == ([], None), "TODO 5: no matches, no cursor"
