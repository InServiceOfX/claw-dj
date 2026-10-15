<!-- pdd-story-areas: scan_library, library_index, playlist_editor -->

# User Story: A stopped scan does not block Check for new music

## Story

As a DJ, I can press **Check for new music** whenever the music volume looks
like itself, so an old, broken, or unfinished scan does not leave me stuck.
A scan that finishes replaces that trouble with the normal result. A severe
problem is shown to me and written down, and I can try again.

## Acceptance criteria (observable)

1. **The button is for starting a scan**
   - On Curate, **Check for new music** starts an incremental scan of the
     active collection's folders.
   - The button is unavailable only while a scan is actually in progress in
     this editor.
   - While that scan runs, a meter and a terminal-style log sit with the
     button. The log updates as files are found and as tags are read. The
     total is unknown during the walk, so the meter moves without pretending
     to know the end until the file count is known.
   - A previous scan that quit, was killed, crashed, or stopped halfway does
     not keep the button disabled.

2. **A nominal volume is scanned**
   - The volume is nominal when its scan folder is present and readable and
     the walk looks like that collection's library, not like an empty or
     partial mount.
   - In that case the scan proceeds. Unchanged files are skipped. New and
     changed files are read. The panel then shows the normal line:
     `N new · N changed · N unchanged · N need tags`.
   - That successful result clears the interruption or error from the scan
     before it.

3. **An incomplete scan can be started again**
   - If the editor quits or the scan stops before it finishes, the panel
     stops saying it is scanning.
   - I can press **Check for new music** again without deleting the library
     or the collection.
   - The next successful scan is the one that counts. Progress left behind
     by the incomplete scan is not a lock.

4. **A severe error is visible and is not a lock**
   - If the folder is missing, the volume cannot be read, or the scan fails
     outright, the panel says what went wrong in plain language.
   - The same fact is kept in the scan record and in the editor log.
   - The button works again after that message. The library already indexed
     stays as it was. A doubtful mount does not mark a large part of the
     library missing. That case finishes with a warning, not a stuck scan.

## Must not

- Disable **Check for new music** because an old `running` flag was left
  behind.
- Hide a severe error behind a spinner that never ends.
- Treat a warning, such as a flaky mount that was not trusted, as a failure
  that blocks the next scan.
- Start lyrics, network lookups, or Mixxx analysis as part of this check.

## Related

- Healthy first index and incremental re-check:
  `story__when_i_mount_a_music_volume_i_can_index_it_and_curate_a_set_with_the_dj_brain.md`
