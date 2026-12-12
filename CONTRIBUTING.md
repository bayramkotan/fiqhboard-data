# Contributing

- Change the JSON, then run `fqb validate .` — it must say *0 error(s)*.
- Give every position its source: `{"work": "kashshaf", "vol": 1, "page": 85, "quote": "(والنية شرط لطهارة الحدث) …"}`;
  set `"status": "reviewed"` only when the passage has been read and says what the cell says.
- Check a position against its work: `python tools/locate.py WORK "phrase"` gives the volume and page.
- A new work goes into works.json first, its text into `WORKS` in tools/fetch_sources.py (an OpenITI version), then
  `python tools/fetch_sources.py`; a new term into terms/general.json and the school's own dictionary.
- One topic per pull request, please.
