# 101. What this is

Your phone may already keep a diary of where you have been: Google Maps calls it Timeline. This project reads that file and draws your year as a film in pencil: where you live, every trip, every day out, and how far you travelled in total.

- **Nothing is made up.** No picture or place comes from an AI. The film is calculated from your record, and a check compares the finished film with the record again
- **Nothing is uploaded** when you make it on your own computer. With an agent in the cloud it is: see [102 Privacy](102-privacy.md)
- **You do not need to know how to code.** Claude, or another agent, runs the commands. You export a file, look at a table of trips, and say yes

The film has these scenes:

| Scene | What it shows |
|---|---|
| Opening | A globe, your title, how many trips |
| Home | The districts you spent time in before the first trip |
| Trips | The flight, then the city: streets you moved along, districts you stayed in for 30 minutes or more |
| Day trips | Days unusually far from home, all in one scene |
| Ending | The total distance, times around the Earth, trips, countries, days away |

The sample is the year of a rabbit who does not exist. Its record is written by [make_timeline.py](../../examples/make_timeline.py).
