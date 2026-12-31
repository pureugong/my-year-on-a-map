# 302. Rules

`uv run film.py check` compares the film with the record and looks at every quarter second of it. `make` and `sample` do this by themselves. A film that breaks a rule is not finished.

| Rule | It checks | When it breaks |
|---|---|---|
| 1-1 | Every trip in the record is in the film | Left out on purpose? Use `skip` |
| 1-2 | No trip is made up | Do not edit `my/film.js` |
| 1-3 | Dates are within a day of the record | Run `preview` again |
| 2-1 | Every unusually far day is in the film | Three times your usual distance, at least 20 km. Use `skip` for days you do not want |
| 3-1 | Every city with enough stops gets a close-up | Run `preview` again. Still broken? Please open an issue |
| 3-2 | Every coloured district was visited for 30 minutes or more | Driving through does not count |
| 3-3 | Every named place was visited for 30 minutes or more | Same |
| 4-1 | Flights go between airports near the trip, and the total by air is that of the flights in the record | A wrong airport was found. Please open an issue |
| 4-2 | The numbers at the end are right | Run `preview` again |
| 4-3 | Scenes are in date order | Run `preview` again |
| 4-4 | Distance on land and sea is added | Run `preview` again |
| 4-5 | The distance never stops growing | A scene stands still |
| 5-1 | Words do not overlap | Shorten a name with `rename` |
| 5-2 | Words are not cut off at the edge | Shorten a name with `rename` |
| 5-3 | No empty map for more than a second | The camera looks at the sea. Please open an issue |
| 5-4 | Every coloured district is named | Its name found no room. Please open an issue |
| 6-1 | No private words on screen | `rename` or `hide` |
| 6-2 | Dates show the month, never the day | A name contains a date |
| 7-1 | No errors while drawing | Please open an issue with the message |
| 7-2 | Size, frames a second and length are right | The film was cut off. Make it again |
| 7-3 | Nothing freezes or goes black | Make it again |
| 8-1 | Loudness, and no gaps in the sound | `film/sound/music.mp3` is missing or was changed |

Do not loosen a rule to get a film through. A rule is there because a film once went wrong that way.

The rules cannot judge whether it looks good. Look at the picture with all scenes yourself.
