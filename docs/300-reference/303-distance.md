# 303. Distance

The number on screen is never typed in. It is calculated from the record and compared with the finished film.

**Total = by air + by land and sea.** Divided by 40,075 km it gives the times around the Earth.

- **Between two points**: the shortest way over a round Earth with a radius of 6,371 km (haversine)
- **By air**: the length of the flight path that is drawn, from airport to airport, cut into 160 pieces. It is a calculated path, not the real one the plane took. With a change of planes, each flight counts
- **What is a flight**: what your phone wrote down, but phones often call a flight a train or a car ride. So a ride also counts as a flight when nothing on the ground is that fast, or when it is over 220 km/h and crosses more than 60 km of sea or goes from airport to airport
- **By land and sea**: the points in your record, added up. Jitter while you stand still is left out, and so are flights. Trains and cars count here, also when the phone recorded nothing on the way

The record has a point about once a minute at best. Bends in between are lost, so the real distance is a little longer. That is why the film says "about".
