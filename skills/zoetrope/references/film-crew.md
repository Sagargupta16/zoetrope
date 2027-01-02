# The film crew

How a film is thought through before anything is drawn. One session plays six people in order, and each writes one part of one page, `film.md`, in the film's folder. The next person works from that page and not from memory, and so do the builder, the reviewer and the studio's agents.

Use it when the film tells a story, when someone asks for something cinematic, a trailer, a short film or a brand film, or when asked for a film plan; offer it for anything else over about 20 s. **A clip of about 15 s takes the short form**: the producer's one sentence, the director's turn and the shot list, nothing else.

It adds no approval: `film.md` is what step 5 of the skill shows, and its shot list is the storyboard.

| | Who | Decides | Writes in `film.md` | Done when |
|---|---|---|---|---|
| 1 | Producer | is it worth making, for whom, how long, which engine, what could sink it | Plan | the message is one sentence and the biggest risk has an answer |
| 2 | Scriptwriter | what happens and what is said | Story, Lines | a cold reader stays to the end |
| 3 | Director | how it should feel, and the one thing people remember | Treatment | every scene has a want and a change |
| 4 | Cinematographer | where the camera is, why it moves, where the light comes from | Shots, Light | `qa.py shots film.md` ends OK |
| 5 | Sound designer | what is heard, and when nothing is | the shot list's Sound column | both silences are placed |
| 6 | Editor | what goes, and why each cut is where it is | the finished page | nothing is left that can be cut |

Three people can send the page back: the director to the scriptwriter (a scene where nothing changes), the editor to the director (two shots that say one thing), the producer to anyone (it no longer fits the length or the time). Once each, then decide.

## 1. Producer

- **The sentence.** What the viewer believes or does afterwards. If it needs an "and", it is two films.
- **The engine.** Pillow for type, charts, product pieces and the 41 cards; the studio for narrated films over pictures, characters and maps; Blender plates for real 3D. What none of them do (live footage, a real actor's face) is said now, with the substitute.
- **The cost**, from the last build of that kind, not from hope: a render is minutes, the thinking and the rounds of review are most of the time. 3D takes the most.
- **The risk.** The one shot that may not work. It is made first, as a still or a rough, before the other shots exist.
- **What is not in it.** Two or three things left out on purpose, so nobody adds them in round three.

## 2. Scriptwriter

- **Logline**: somebody wants something, something is in the way, and it costs them. For a product or an idea the somebody is the viewer.
- **Beats**: how it starts, what breaks that, the try that fails, the turn, how it ends. The end answers the first picture. In a short film each is one or two shots, and the failed try is the one people leave out and miss.
- **Show it, then see whether it still has to be said.** Cross out every line the picture already tells. What is left is the script.
- **Lines** are for the ear: one thought each, a strong word last, no line that only joins two others.
- **The cold read** (`studio/templates/readers/cold-read.md`, a new reader, only the lines) comes before any voice.

## 3. Director

`playbook.md` section 5 is the craft list: three shapes before one, one turn, a benchmark, the two silences. The treatment answers five questions in a line each:

1. **What does it feel like**, in two words that pull against each other (lonely and stubborn, grand and silly)?
2. **Whose film is it?** The camera stays with them, and what they do not know we do not see, unless the joke is that we do.
3. **What is the one image?** The frame someone would describe to a friend. Everything before it makes it cost something.
4. **What changes, scene by scene?** One word going in and one coming out (safe, exposed). A scene with the same word twice goes back to the scriptwriter.
5. **What do we hold back**, and until when? Name what the first half must not show.

## 4. Cinematographer

Every shot answers one question: what does this frame tell that the last one did not? That answer is the `Why` column.

### Size

| Size | Shows | Use it for |
|---|---|---|
| Extreme wide | the place, a figure as a speck | scale, loneliness, the start and the end |
| Wide, full | the whole body and the ground | where things are, movement, a fall |
| Medium wide, medium | knees up, waist up | doing something, two people |
| Medium close, close | chest up, the face | a decision, a feeling, the moment it changes |
| Extreme close | eyes, a mouth | the peak, once |
| Insert | a hand, a switch, a number | what the viewer must notice |

- **Cut by two steps or not at all.** Medium to medium close on the same thing looks like a mistake; wide to close looks like a choice.
- **Save the closest shot for the turn.** Close from the start leaves nowhere to go.
- **Wide again at the end**, from where it began, so the change can be seen.

### Camera

| Move | Says | Do not use it for |
|---|---|---|
| Hold | look at this; I trust it | filling time |
| Push | it matters, we are getting it | every shot: one or two a film |
| Pull | what it costs, how alone, the bigger picture | the middle of an action |
| Pan, tilt | and over there is this | looking for the subject |
| Track | we go with them | a subject that stands still |
| Crane | the story leaves the ground | the first shot and the last, not both |
| Orbit | the world turns round one person | flat drawings: it needs real depth |
| Handheld | nobody is in control | calm |
| Dolly zoom | the floor goes | more than once |
| Rack focus | not this, that | two things at one distance |
| Whip | meanwhile; quick | two in a row |

- **The camera moves for a reason in the picture**: somebody moves, looks or understands. It starts a little after them and stops a little after them.
- **Screen direction.** Whoever goes right keeps going right until we see them turn. Two people who face each other keep their sides for the whole scene: stay on one side of the line between them.
- **Height.** Eye level is neutral, low makes big, high makes small. Change it when power changes hands.
- **Room.** Leave space in front of a face and ahead of a walk. Take it away when they are trapped.
- **Depth.** Something near, something in the middle, something far, and the near layer moves most. This is most of what makes a drawn film look filmed.

### Light and colour

- **One source per scene that the viewer could point at**: a window, a lamp, a screen. Everything else is what it leaves dark.
- **The brightest thing in the frame is the thing to look at.** Squint: if the eye goes elsewhere, the light is wrong, not the drawing.
- **A colour script**: one line per scene with its main colour and its accent, in order. Read down it like the film without pictures. It has to change at the turn, and the accent is kept back until it means something.
- **Warm against cool** parts a person from a place. Dark is a colour with light in it, not black.

### The same words in each engine

| | Pillow engine | Studio | 3D plates |
|---|---|---|---|
| Push, pull | `blocks_fx.push_in`, `pull_out` | `cam: {"from": 1.0, "to": 1.15}`, or the other way round | `st.camera(at=...)` moved in `pose(t)` |
| Pan, tilt, track | `plates.Shot` moves, or the scene's own offset | `cam` `x`, `y`: a list of two, in px | `at` and `look` moved together |
| Depth | `plates.parallax` | layers in a film's `graphics.js`, each moving by its own share of the camera | real |
| Rack focus | `blocks_fx.rack_focus` | `grade: "blur"`, or a blur in `graphics.js` | `fstop` and `focus` |
| Dolly zoom | `blocks_fx.dolly_zoom` | in `graphics.js` | `lens` against `at` |
| Whip, punch | `blocks_fx.whip_pan`, `zoom_through` | `tin`: `whip`, `zoom`, `punch` | cut between plates |
| Handheld | the scene's own seeded drift | `cam.shake` in px | a seeded drift on `at` |
| Lens | none | none | `lens`: 35 wide, 50 normal, 85 a portrait |
| Light | the scene's palette, `light_leak`, `vignette` | `grade`, `bright`, `shade` | the stage's lights |

In the studio a drawn scene pushed past about 1.25 should be drawn larger instead, and `cam` moves the picture and not the overlays: a `figure` that has to move with its world is drawn inside that world.

## 5. Sound designer

- **Three layers, written per shot**: the place (wind, a room, a hum), what is done (a step, a switch), and the music. Most shots need two of them.
- **Sound leads.** Let the next place be heard a moment before it is seen. Let the last sound run over the cut when the feeling should go on.
- **The music knows the story**: it changes at the turn, not every eight bars.
- **Two silences** (`playbook.md` section 5): before the turn and before the peak.

## 6. Editor

Read the shot list from top to bottom and cut before you fix:

- Cover each row. If nobody would ask what happened, it goes.
- **Cut for a reason**: a look (then what they see), a move (finished in the next shot), a sound, a beat, a changed mind. "It has been three seconds" is the weakest one.
- **Shots get shorter toward the turn, and the one after it is the longest.** That breath is where the feeling lands.
- Get in late, get out early: the shot starts when the hand is already on the door.
- Then run `python <skill>/engine/qa_shots.py film.md` and `qa.py holds film.md`. The first reads size, camera, reason and clock; the second reads whether the words can be read.

## The page

Copy `film-plan.md`, beside this file, to `<film folder>/film.md` and fill it from the top. In the studio it goes into the build folder, `builds/<nn-slug>/film.md`, next to `brief.md`, and the film's agents read it there. Its shot list starts `Plan(..., format="story")`, so that a held shot, a silence or an ending with no end card is a question and not a fault.

What `qa.py shots` looks at:

- FIX: a row with no start and end, a gap or an overlap in the clock, no size, no camera, no reason.
- NOTE, each a question for the director: two shots in a row with one size and one camera; three or more of one size in a row; and in a film of 20 s or more, fewer than four camera moves (a hold counts), nothing close, nothing wide, or a camera that never rests.

It reads the words in the table, not the pictures. Whether the light leads the eye and whether the turn lands is for the reviewer, who gets `film.md` with the frames.
