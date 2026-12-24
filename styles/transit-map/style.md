---
name: Transit Map
status: built
good_for: a process, a journey or a system, how the parts of a thing connect
mood: clear, playful, going somewhere
brand: styles/transit-map/brand.json
preview: docs/img/style-transit-map.jpg
---
A metro map used as a diagram: thick coloured lines at 0, 45 and 90 degrees, a tick for a stop, a white ring where lines meet, a pale river for context.

- **Palette**: a warm white page, dark blue `ink` for words and rings, one full colour a line (`primary`, `secondary`, `accent`, `violet`, `plant`). A colour means its line and nothing else in the film.
- **Line**: `transit.Net`. `N.line(name, colour, points)` takes grid points and finds the bends; lines that share a stretch run side by side with one gap, also round a bend. `N.station(name, point)` puts a tick on one line and a ring over two or more. `"manner": "transit"` gives white cards the dark ring of an interchange (`manner_opts`: `ring`).
- **Names**: each one finds its own clear place, off every line, ring, other name and the legend, on one row or two. With no place left the map stops and says which name: move that station or make the cell larger. `side='n'` asks for one place.
- **Type**: IBM Plex Sans Condensed, Bold and Medium (OFL), upper and lower case.
- **Texture**: none. The backdrop is the same pale river and three faint lines; behind a map use `pattern='none'`.
- **Motion**: `N.draw(ctx, k)`: the lines grow from their first station, one after another at one speed, and a station comes up with its name just after its line has passed. `N.train(ctx, line, N.ride(line, t))` sends a train that waits at each stop. `quiet={line: k}` lets the other lines step back while you talk about one. `N.where(line, u)` is a point for the camera to follow.
- **Watch for**: a station on a bend leans its tick, so put it on a straight piece. More than about six lines or 25 stations on one picture is too much for a phone. Design your own network: a real one's map, sign, line names and set of colours belong to somebody.

![A made-up map of how a film gets made](../../docs/img/transit-map.jpg)
![The same map growing](../../docs/img/transit-map-growth.jpg)

`python -m motionkit.transit out/map.png` draws the first picture, `--strip` the second, and `--check` asks the map for its angles, its names and its growth. Built means the kit draws it today; no film in it has been approved yet.
