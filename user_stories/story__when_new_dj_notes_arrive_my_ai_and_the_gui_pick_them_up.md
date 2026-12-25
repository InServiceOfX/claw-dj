<!-- pdd-story-status: implemented-2026-12-24-awaiting-human-acceptance -->
<!-- pdd-story-areas: dj_notes, library, ordering, build, curate -->
<!-- pdd-story-prompts: prompts/brain/note_files_Python.prompt, prompts/brain/shared_notes_Python.prompt, prompts/brain/order_constraints_Python.prompt, prompts/brain/plan_mix_build_Python.prompt, prompts/brain/api/api_dj_notes_Python.prompt, prompts/brain/web/dj_notes_JavaScript.prompt -->
<!-- pdd-story-dev-units: note_files_Python.prompt, shared_notes_Python.prompt, api_dj_notes_Python.prompt, dj_notes_JavaScript.prompt -->

# User Story: New DJ notes reach my music without me carrying them

## Story

As a DJ who listens closely, I say what I heard once ("the beat starts at
0:06", "never play this part", "keep these two together") and it is kept in
git. On any computer, my AI agent and the editor see what is new, add it to the
songs I have there, and the next mix follows it. They are strong
recommendations: now and then a mix may break one, but not often.

## Acceptance criteria

1. A note is a plain text entry I can read, write and review in git, in words
   close to mine, with who heard it and when.
2. An agent starting work on a mix, and the editor's Curate page, tell me which
   notes are new for the songs I have. Looking changes nothing. Adding is one
   command or one button, and says what was added.
3. A time point is used only on the recording it was heard on. Another mix,
   edit or pressing with the same name is left alone and listed, so nothing
   starts at the wrong place.
4. Whatever I typed for a song stays, word for word, and my own settings win.
   A note I edit or take out here is not put back behind my back.
5. After a Build, a song comes in where the note says, never plays what it
   rules out, is out before the part I do not want, and plays through the
   passage I love. Songs I asked to hear together are together, and a song for
   the end of the mix is near the end.
6. A bunch I made for one mix wins over a note. I can switch one order note off
   for one mix. A note that has to wait for a missing song says which one.
7. A start I chose is not moved to make the snares match. The song before it
   leaves a beat earlier instead.
8. A mix that is already built does not change until I build it again, and the
   editor says so when notes arrived after the Build.
9. A note I type in the editor can be written back to the files, so it is not
   lost with one library or one drive.
10. Notes hold no music files, file paths or private details. A broken entry is
    reported and never hides the good ones beside it.

## Example

"For us the song starts at 0:42" (Can't Knock The Hustle). On the computer with
that recording, the next Build brings the song in where the beat starts, and no
part of the monologue ever plays, not even under the song before it. On a
computer without the song, nothing happens except that the list says it is
missing.

Source: [Ernest's request](../docs/requirements/requests/2026-12-24-versioned-dj-notes.md).
