"""The stack, from a night's files, TWENTY-FIRST handover folder (Dec 10): the tool's live file (commit 03eddf6; the nineteenth handover's, byte for byte)
with ONE new switch, ON.  With switch 31 off it is the live tool lineup for lineup, pick for pick and file for file (Prototype/core8/h21_same.py, 47 nights).

  NEW (switch 31, sw_big_stud, ON).  The big-slate studs: on a slate of big_games (8) games or more, a file player priced big_stud_sal ($8,000) or more
    never counts as beyond tonight's depth (Night.B40) IF his game is in the lower half of the slate by total (big_low_total), so a passing
    lineup may hold him however deep he stands on the file's most-used list.  The total is LineStar's VegasTotals (read_linestar now returns it as a fifth
    value, match_linestar as a third).  With no LineStar file, or no totals in it, the switch does nothing.  He still
    has to pass everything else: the list, the under-5% cap, the minutes, salary, the core and the seats.  Nobody is put in any lineup by it.  On a
    slate under big_games games it does nothing.  Night.big_stud_log = what it did; stack.py writes it into counts.json (big_stud_tonight) and the
    notes (BIG SLATE STUDS: ...).

Below, the nineteenth handover's own words, unchanged.

The stack, from a night's files, NINETEENTH handover folder (Dec 10): the sixteenth handover's file (the tool as it runs, commit 6588d09) with
FOUR new switches, all ON.  With switches 27, 28, 29 and 30 off it is the sixteenth handover lineup for lineup, pick for pick and file for file
(checked on all 47 nights by Prototype/core8/h19_same.py).  Switches 25 (the seventeenth handover, chalk late) and 26 (the eighteenth, the end
filter) are NOT in this file: 25 waits on its own; 26 is replaced by switch 30.

  NEW (switch 27, sw_short, ON).  The short build: no chop and no cut.  The pile is the passing lineups as the file has them (the same eight players
    kept once, file order).  With 27 on these are off whatever RULES says: the threes cut (3), the top half (5), the LineStar cuts (8, 9), the
    three-seat chop (17, 18), the Ceiling cap (19), the stand (20), protect both (21), the minutes floor (23), two under 20 (24) (SHORT_OFF).  Every
    count the night makes while it is read (the depth step, the core move, the low-minutes rule, switches 29 and 30) is made on that pile.  The pick
    (the spread, switch 15's bench hold) and the 20-entry sets (switch 22) are as before, drawn from that pile.
  NEW (switch 28, sw_left_size, ON).  Salary left by slate size, in place of max_left: left_2 ($500) on 2 games or fewer, left_3 ($300) on 3 games,
    left_4 ($200) on 4 games or more.
  NEW (switch 29, sw_last_any, ON).  The last man (switch 2), two guards: with 2 or more players qualifying (switch 2's own test: a file player, price
    last_price or less, projected last_own % or more, his team last_out or more regulars out), every lineup holds at least ONE of them, not all; and
    the last man, one or several, is not made on a night he would leave fewer than min_pile (150) lineups (the night is read again without him).
  NEW (switch 30, sw_sheet_seat, ON).  The sheet seat: tonight's seat players = the file players the night sheet reads "over the field" (sheet_rows: a
    minutes jump or a new start, and not cheap for his average) projected ss_own (10)% owned or more in the projections file (no figure counts as 0).
    Every lineup holds at least one of them.  A seat player who is also a core player (after the core moves) goes in EVERY lineup (he fills both).
    With one seat player he goes in every lineup.  With none it does nothing.  Not made with no record or no form (the read needs both), or on a
    night it would leave fewer than min_pile lineups (the night is read again without it; the notes say so).
  The notes say what each did every night (SHORT BUILD, SALARY LEFT, LAST MAN, SHEET SEAT, IN EVERY LINEUP) and counts.json holds the same facts
  (short_build_tonight, salary_left_tonight, last_man_tonight, sheet_seat_tonight, in_every_lineup_tonight).

Below, the sixteenth handover's own words, unchanged.

The stack, from a night's files, SIXTEENTH handover folder (Dec 9): the fifteenth handover's file with ONE new switch, ON, ONE new input (the form) and
the night sheet.  With switch 24 off it is the fifteenth handover lineup for lineup and pick for pick (checked on all 45 nights by
Prototype/core8/h16_same.py).

  NEW INPUT, the form:  Night(..., form={player name: (his average minutes over his last 10 games played this season before tonight, how many of his
  last 5 games played this season he started)}), from the same box scores as the record (games with minutes only, as the record counts them).
  stack.py reads it from --form player_form.csv (player, last10_minutes, starts_last5).  A player with no game this season is left out or written with
  empty cells.  He is found the way his record is (Night.form_of = Night.rec on the form).
  Optional, for the sheet only:  Night(..., out_names={team: [the regulars out tonight]}); stack.py reads them from the third column of
  regulars_out.csv when it is there ("Name (27.1 min) | Name (24 min)").

  NEW (switch 24, sw_two_low, ON).  Two under 20, the last step of the pile, after the minutes floor and before the pick, on every slate size:
    an UNDER-20 player = the record gives him tl_games (3) or more games this season and an average under tl_line (20) DraftKings points;
    he HAS A REASON tonight when his projected minutes (the projections file's Mins) are tl_jump (4) or more over his last-10 minutes ("minutes jump"),
      or the file marks him starting, the record gives him tl_role_games (5) or more games and he started tl_role_starts (2) or fewer of his last 5
      ("new start");
    a pile lineup holding more than tl_max (1) under-20 players with NO reason is dropped;
    made whole or not at all: if it would leave fewer than min_pile (150) lineups it is not made and the notes say so;
    with no record or no form given it is not made and the notes say so.
  Night.two_low_read() = every player's read {i: (under 20?, his reason or '')}.  Night._two_low_plan(pile) = the step.  Night.two_low_log = what it did
  tonight (set by Night.pile()).  two_low_note(night) = one line for the notes, every night ("TWO UNDER 20: ...").  two_low_log(night) = the same facts
  for counts.json (two_low_tonight).  stack.py writes both.

  NEW, the night sheet (no switch; no step of the build reads it).  sheet_rows(night, pile) = one row for every player with a projection over 0, most
  owned first: price, projection, minutes, ownership, starting, his record and form, the regulars out on his team, WHY (teammate out, minutes jump, new
  start, cheap for his average), under 20 or not, counted by switch 24 or not, the sheet's read against the field, and his share of the file's lineups
  and of the pile.  write_sheet(night, pile, path) writes sheet.csv; sheet_note(night, pile) = one line for the notes ("SHEET ...": every player
  projected sheet_own (20)% owned or more, and why).  stack.py writes both.  It is made fresh every night from that night's files and box scores, so it
  needs no upkeep; kept with the night's inputs it is the history the lines above are read again from.
    cheap for his average = his season average for each $1,000 of salary is in the top quarter of tonight's file players projected 20 minutes or more;
    the read = "over the field" with a minutes jump or new start and not cheap, "under the field" when cheap with neither, else "at the field".

Below, the fifteenth handover's own words, unchanged.

The stack, from a night's files, fifteenth handover folder (Dec 8): the fourteenth handover's file with ONE new switch, ON.  With switch 23 off it is
the fourteenth handover lineup for lineup and pick for pick (checked on all 45 nights by Prototype/core8/h15_same.py).  No new input: the Mins column of the
projections file is already read (Night.MINS).

  NEW (switch 23, sw_min_floor, ON).  The minutes floor, the last step of the pile, after the stand and before the pick, on a slate of mf_max_games (2)
  games or fewer only:
    a pile lineup holding a player Stokastic projects under mf_line (15) minutes is dropped (a player with no Mins counts as under);
    made whole or not at all: if it would leave fewer than min_pile (150) lineups it is not made and the notes say so;
    on a slate of more than mf_max_games games it is not made (on 3 and 4 games the real top 20 hold such a player more often than the pile does).
  Night._floor_plan(pile) = the step.  Night.minfloor_log = what it did tonight (set by Night.pile()).  minfloor_note(night) = one line for the notes,
  every night ("MINUTES FLOOR: ...").  minfloor_log(night) = the same facts for counts.json (minutes_floor_tonight).  stack.py writes both.

Below, the fourteenth handover's own words, unchanged.

The stack, from a night's files, fourteenth handover folder (Core, Chalk And The File, Dec 8, a back-and-forth with Cam): the thirteenth handover's file
with THREE new switches, all ON.  The Ceiling cap (switch 19) is the thirteenth handover's, unchanged, and comes first.  With switches 20, 21 and 22 off it
is the thirteenth handover lineup for lineup and pick for pick (checked on all 45 nights by Prototype/core8/h14_same.py).  No new input file: the stand
reads the player record the build already takes (--record), switch 22 reads the Win% column of the lineup file the build already takes.

  NEW (switch 20, sw_stand, ON).  The stand, the last step of the pile, AFTER the Ceiling cap (Night._stand_plan):
    step 1: a pile lineup holding two or more players from beyond tonight's depth (Night.B40) is dropped;
    step 2: a player from beyond the depth who FAILS the minutes read is held to stand_share (0.15) of the pile: lim = int(stand_share * the pile entering
            step 2); the players over lim, most-held first (then the name); for each, his lineups are dropped from the END of the pile until lim are left;
    the minutes read (Night.stand_fails): he passes only with stand_games (3) or more games in the record AND projected minutes (the projections file)
            stand_minutes (3.0) or more over his season minutes a game; season minutes = the record's average points a game / its points a minute;
    each step is made whole or not at all: a step that would leave fewer than min_pile (150) lineups is not made and the notes say so.
    The order matters: both cuts stop at min_pile, so the Ceiling cap takes the room first on a small pile.
  NEW (switch 21, sw_keep_both, ON).  Protect both, in Night.chop: on a night the core is still the lineup file's own two players (neither stepped down by
    switch 6, moved off by switch 10, or changed any other way: Night.pair_unmoved), a passing lineup that holds BOTH is not chopped: it goes into the pile
    as it is.  Nobody is forced in: a lineup with one of them is chopped as before.  Only the pile-building call is touched (the call most_removed makes to
    read the night is not), so the chop decision and the night kind are what they were.
  NEW (switch 22, sw_win20, ON).  The 20-entry sets only (draw20, win20_plan): each 20 is drawn at random, as before, but from the pile less its lowest
    Win%: the pile lineups are ordered by the Win% the lineup file gives the file lineup each came from (highest first, ties in pile order), the first
    max(win20_floor (40), round(win20_keep (0.80) * the pile)) are kept, in pile order, and the 20 are drawn from those.  The mini-MAX's 150 are picked from
    the whole pile as before.  Not applied when the lineup file has no Win% column.
  Night.stand_log = what the stand did tonight (set by Night.pile()).  stand_note(night), keep_note(night), win20_note(night, pile) = one line each for the
  notes, every night ("THE STAND: ...", "PROTECT BOTH: ...", "20-ENTRY SETS: ...").  stand_log(night), keep_log(night), win20_log(night, pile) = the same
  facts for counts.json (the_stand_tonight, protect_both_tonight, win20_tonight).  stack.py writes all of them.

The thirteenth handover's own notes follow, unchanged.

The thirteenth handover folder (NBA Dropping Dead Lineups By Ceiling Deep Dive Report 12-07): the twelfth handover's file
with ONE new step, the Ceiling cap (switch 19).  Nothing else changes: with switch 19 off it is the twelfth handover lineup for lineup and pick for pick
(checked on all 45 nights by Prototype/ceil/h13_same.py).  No new input: the Ceiling column of the projections file is already read (Night.CEILV).

  NEW (switch 19, sw_ceil_cap, ON).  The last step of the pile, after every other cut and before the pick:
    each pile lineup's total = its eight players' Ceilings (the projections file's Ceiling column) added;
    the lineups with the HIGHEST totals are dropped: cap_share (0.30) of the pile, rounded down, counted from the top;
    it never leaves fewer than min_pile (150) lineups: on a small pile it drops from the top only until min_pile are left;
    two lineups with the same total: the one later in the pile stays;
    not applied (the pile is left as it is and the notes say why) when the switch is off, when the pile holds min_pile lineups or fewer, or when a
    player in a pile lineup has no Ceiling in tonight's projections file.
  It is a drop only: the mini-MAX's 150 are spread, and each 20 drawn, from what is left, exactly as before.  It names no player and holds no count of
  any kind of lineup.
  Night.cap_log = what it did tonight (set by Night.pile()).  cap_note(night) = one line for the notes, every night: "CEILING CAP: ...".
  cap_log(night) = the same facts for counts.json (ceiling_cap_tonight).  stack.py writes both.

The twelfth handover's own notes follow, unchanged.

The twelfth handover folder (NBA What Kind Of Night Is Tonight Deep Dive Report 12-07): the eleventh handover's file
with ONE new step, the night kind (switch 18).  Nothing else changes: with switch 18 off it is the eleventh handover lineup for lineup, and with
switch 17 off as well it is the tenth handover pick for pick (both checked on all 45 nights by Prototype/kind/h12_same.py).  No new input.

  NEW (switch 18, sw_night_kind, ON).  Before the pile is made the build names tonight's kind, from files it already reads:
    no_chop      the chop decision says no chop tonight (the player the plain chop would take most is 50% owned or more).
                 The build: the passing lineups as the file has them.  Unchanged from the tenth handover.
    chop_moved   the chop runs AND the core has been moved off the file's most-used player: the player in the most lineups of the file is one
                 of the file's two core players and switch 6 (the one-core rule) or switch 10 (the chalk rule) took him out of the core.
                 The build: the chop at two and three seats together (switch 17's three-seat lineups join the pile), on seats3_min_games (5)
                 games or more.
    chop_plain   the chop runs and the core has not been moved off the file's most-used player.
                 The build: the chop at two seats.  Unchanged from the tenth handover.
  kind_seats3 = the kinds whose build adds the three-seat lineups (as shipped: chop_moved only).
  Night.night_kind() = the kind.  kind_note(night) = one line for the notes, every night: "TONIGHT: tonight is X, so the build is Y".
  kind_log(night) = the same facts for counts.json (night_kind).  stack.py writes both.

The eleventh handover's own notes follow, unchanged.

The eleventh handover folder (NBA Learn The Swap From The Winners Deep Dive Report 12-07): the tenth handover's file
with ONE new switch.  Nothing else changes: with switch 17 off it makes the tenth handover's lineups pick for pick (checked on all 45 nights by
Prototype/mk/h11_same.py).  It reads the same files; no new input.

  NEW (switch 17, sw_seats3, ON).  On a night the chop runs, on a slate of seats3_min_games (5) games or more (up to seats3_max_games, None = no
  top): after every passing lineup has been chopped at two seats, every passing lineup is chopped again at THREE seats (the same chop: the
  lineup's most-used player who can be changed goes out for the next player down the list who fits, three times over) and those lineups join
  the pile AFTER the two-seat lineups, in passing order.  The same eight players are kept once (the first), so a three-seat lineup that is
  already in the pile is not added.  Then the cuts (switches 3, 8, 9) and the picks, unchanged, on the larger pile.
  A night with no chop (the chop decision) is not changed.  A slate under the line is not changed.
  seats3_note(night) = one line for the notes, every night: whether the three-seat lineups joined the pile tonight, how many, or why not.
  stack.py writes it into the notes (THREE SEATS: ...) and the same facts into counts.json (three_seats_tonight).

The tenth handover's own notes follow, unchanged.

The tenth handover folder (NBA LineStar By Slate Size Report 12-05): the ninth handover's file with ONE new switch
and one old switch turned on.  Nothing else changes: with switch 16 off and switch 9 off it makes the ninth handover's lineups pick for pick, and with
no LineStar file (or with switches 8 and 9 off) it makes the ninth handover's build with the LineStar cuts off, lineup for lineup (checked on all 43
nights by Prototype/ls10/h10_same.py).  It reads the same files; no new input.

  NEW (switch 16, sw_ls_size, ON).  Each LineStar cut is made only on the slate sizes it is set for.  A slate's size is its number of games
  (Night.games: the projections file's teams with a priced player, halved; the number switch 10 already reads).
  The gap cut (switch 8) is made on a slate of ls_min_games (5) games or more, up to ls_max_games (None = no top).  On a smaller slate it is
  not made.  The Consistency cut (switch 9) is made from ls_cons_min_games (0 = every slate) to ls_cons_max_games (None = no top): handed over
  on every slate size.  A cut not made for the slate's size leaves the pile as it is and writes a row in Night.cuts saying so.
  With switch 16 off both cuts are made on every slate size, as in the ninth handover.
  CHANGED SETTING (switch 9, sw_ls_cons, now ON).  The Consistency cut, in the file since the sixth handover and off until now.
  No LineStar file (or none of its names found): neither cut is made on any slate size and the build is the build with switches 8 and 9 off.
  linestar_note(night) = one line for the notes, every night: how many games, and for each cut whether it was made tonight and why or why
  not.  stack.py writes it into the notes (LINESTAR: ...) and the same facts into counts.json (linestar: size_switch, cuts_made_tonight).

The ninth handover's own notes follow, unchanged.

The ninth handover folder (NBA Dead Players Report 12-05): the eighth handover's file with THREE new switches.
Nothing else changes: with switches 13, 14 and 15 off it makes the eighth handover's lineups pick for pick (checked on all 43 nights by
Prototype/dead/dd_h9_same.py).  It reads the same files; no new input.  The one new thing read is a column the projections file already has (Mins).

  NEW (switch 13, sw_low_minutes, ON).  No lineup may hold more than low_allowed (2) players Stokastic projects under low_line (24) minutes.
  A player counts when he has a projection over 0 and his Mins cell is a number under the line; a player with no Mins is never counted.
  It is a condition on a lineup like the others (why_not): it is tested on the file's lineup and again on every lineup the chop makes, so the
  chop cannot bring a third such player in.  It is read AFTER the core and the depth are set (switches 6, 10, 4 and 12), so those are decided
  exactly as before.  If it would leave fewer than min_pile (150) lineups it is not applied that night (Night.not_applied, Night.low_log).
  The chop decision is not touched: it is read the second handover's way on the plain build.  No player is taken out of the pool and no
  player is given a number of lineups: two of them in a lineup is allowed, three is not.
  low_col picks the column: 'mins' (Mins, handed over), 'proj' (Projection) or 'ceil' (Ceiling); low_line and low_allowed the line and the count.
  NEW (switch 14, sw_low_pick, OFF).  The same condition read at the pick only: the pile is left alone and the mini-MAX's 150 are spread among
  the pile's lineups that pass it (the 20-entry contests are not touched).  Not applied when fewer than the contest's entries pass.
  With switch 13 on every pile lineup already passes, so switch 14 does nothing.
  NEW (switch 15, sw_bench_hold, ON).  The bench hold, at the pick only.  The spread takes lineups that are far apart, and that lifts the share of
  lineups leaning on bench players above the pile's own share.  The hold stops that: the mini-MAX's 150 hold lineups with more than
  bench_allowed (1) players the file marks as not starting (Starting is not 'true', projection over 0) in no larger a share than the pile does.
  The spread runs as before among every lineup until that many are in (the pile's share times the entries, rounded), then among the lineups
  that are not such lineups.  The pile is not changed and the 20-entry contests are not touched.  No player is named and none is taken out.
  Night.bench_log = what the hold did; stack.py writes it into counts.json (bench_hold_tonight), list.csv (not_starting) and the notes (BENCH HOLD: ...).
  Night.low_log = the players counted tonight, what the rule left and whether it was applied; stack.py writes it into counts.json
  (low_minutes_tonight), into list.csv (the last two columns) and into the notes (LOW MINUTES: ...).

The eighth handover's own notes follow, unchanged.

The eighth handover folder (NBA Depth By Pool Size Report 12-04): the seventh handover's file with ONE new switch.
Nothing else changes: with switch 12 off it makes the seventh handover's lineups pick for pick (checked on all 42 nights by Prototype/dps/dp_h8_same.py).
It reads the same files; no new input.

  NEW (switch 12, sw_depth_step, ON).  Switch 4 lets no lineup hold a player beyond the 40 most-used in the file.  On a night when that would leave
  fewer than min_pile (150) lineups, the seventh handover gives the rule up and allows ONE player beyond the 40, however deep he stands.  With
  switch 12 on, the build first tries no player beyond the depth_step (45) most-used.  If that leaves min_pile lineups or more, that is tonight's
  depth.  If it does not, the night is built as before (one player beyond the 40 allowed).  On a night when the 40 leaves min_pile or more,
  nothing changes.  It is read before the chop, like switch 4, and after the core is set (switches 6 and 10).  The chop decision is not touched.
  Night.depth_log = what was tried and what tonight's depth is; stack.py writes it into counts.json (depth_tonight) and into the notes (DEPTH: ...).

The seventh handover's own notes follow, unchanged.

The seventh handover folder (NBA Core Off The Chalk Report 12-04): the sixth handover's file with ONE new switch and its
small-slate switch.  Nothing else changes: with switch 10 off it makes the sixth handover's lineups pick for pick (checked on all 42 nights by
Prototype/coc/c7_same.py).  It reads Stokastic's projections file only; no new input.

  NEW (switch 10, sw_chalk_core, ON).  When one of the file's two core players is projected chalk_own (65) % owned or more by Stokastic, he no longer
  counts as the core: every lineup must hold the OTHER core player.  He is not taken out of any lineup; he only stops being enough by himself.  When the
  other core player is flagged by switch 6 (a role player stepping up) or is over the line too, the core is the next pair of the file among players who
  are neither (every lineup holds one of them).  It is read after switch 6 and before the last man.  If the new core would leave fewer than min_pile
  (150) lineups the core is not moved that night (Night.not_applied, Night.chalk_not_moved).  The chop decision is not touched: it is read the second
  handover's way on the plain build, whatever the core is.
  NEW (switch 11, sw_chalk_small, OFF).  The same move on a small slate (small_games = 4 or fewer games), at its own line chalk_own_small.  Off: on a
  small slate switch 10 never moves the core (Night.chalk_small_off names the player who was over the line).
  Night.chalk = the core player or players the core moved off ([] when nothing moved); Night.core_no_chalk = the core before the move.

The sixth handover's own notes follow, unchanged.

The sixth handover folder (NBA LineStar On The Stack Report 12-04): the fifth handover's file with LineStar's projections
file as an OPTIONAL fourth input and two cuts of the finished pile that read it.  Nothing else changes: with both new switches off, or with no LineStar
file, it makes the fifth handover's lineups pick for pick (checked on all 42 nights by Prototype/lso/l6_same.py).

  NEW (switch 8, sw_ls_cut, ON).  After the other cuts, the pile keeps the ls_cut_keep (two thirds) of its lineups with the most projected ownership in
  Stokastic's favour: for each player Stokastic's projected ownership less LineStar's, added over the eight.  A player LineStar does not list adds nothing.
  NEW (switch 9, sw_ls_cons, OFF).  After that, the pile keeps the ls_cons_keep (three quarters) of its lineups with the lowest LineStar Consistency,
  added over the eight (a player LineStar does not list counts as the average of the file's players).
  Night(..., linestar=read_linestar(path)).  A night with no LineStar file, or a file that will not read: both switches do nothing, the build is the
  fifth handover's build, and Night.ls_note says so.  A cut that would leave fewer than min_pile (150) lineups is not made (as every cut here).

The fifth handover's own notes follow, unchanged.

The fifth handover folder (NBA Check Our Work Report 12-04): the fourth handover's file with ONE change to the code
and one setting written the way the tool already runs it.

  CHANGE (switch 7, sw_names, ON).  The lineup file was read by its seat cells, which are DraftKings' spelling.  A player the projections file spells another
  way (Cam Thomas / Cameron Thomas on Dec 3: 395 lineups) was not found and every lineup holding him was dropped.  Now the name is matched (match_names): by
  the file's own 'Lineups' column, which writes the same eight players in Stokastic's spelling, and failing that by the last name, the start of the first name
  and the price.  The DraftKings id, tip and seats, and the box-score record, are found the same way (dk_key, Night.rec).  With sw_names False the file makes
  the fourth handover's lineups.
  SETTING.  star_proj = 1.25 (the fourth handover's file said 1.5; the tool has run 1.25 since Dec 3).
  NEW, EMPTY.  small = {}: settings for a small slate only (small_games or fewer games).  Handed over empty: no version won on the 13 small nights.

It is the second handover's file with seven switches (RULES, 'sw_...').  Each is turned off by itself (True / False).  Six are ON (1, 2, 3, 4, 6, 7); one is OFF (5).

  1. sw_floor        ON.   the list drops a file player projected under 0.75% (was 0.5%) who is placed beyond 70 on the most-used list.
  2. sw_last_man     ON.   on a team with 3 or more regulars out, the player priced $5,500 or less and projected 60% owned or more is in every lineup.
                     Needs one input the files do not hold: how many regulars each team has out tonight (Night(..., regulars_out={team: count})).
  3. sw_threes       ON.   on a chop night the pile keeps only lineups with threes_max (5) or fewer sets of three players that no file lineup puts
                     together (threes_max = 0 is the strict cut: every three already together in some lineup of the file).
  4. sw_none_beyond  ON.   no player beyond the 40 most-used in the file's lineup (the second handover allows one).  It is read BEFORE the chop: the chop can
                     still bring in a player beyond the 40 (recheck_beyond = True would test it again after the chop; off, see the report).
  5. sw_top_half     OFF.  the pile keeps its top half by summed projection.
  6. sw_star_core    ON.   when one of the file's two core players is projected 1.25 times his season average or more (a role player stepping up), every
                     lineup must hold the OTHER core player; the stepped-up one no longer counts as the core by himself.  Needs each file player's
                     games and season average from the box scores (Night(..., record={player: (games, average, points a minute)})).
  7. sw_names        ON.   the name match, above.
  8. sw_ls_cut       ON.   LineStar: the pile keeps its two thirds with the most projected ownership in Stokastic's favour.  Needs the LineStar file.
                     Made on 5 games or more only (switch 16).
  9. sw_ls_cons      ON.   LineStar: the pile keeps its three quarters with the lowest LineStar Consistency.  Needs the LineStar file.  (Was OFF
                     up to the ninth handover.)
 10. sw_chalk_core   ON.   the core moves off a core player Stokastic projects 65% owned or more: every lineup must hold the other core player.
 11. sw_chalk_small  OFF.  switch 10 on a slate of 4 games or fewer (off = the core is never moved there).
 12. sw_depth_step   ON.   on a night when switch 4 would leave fewer than 150 lineups: no player beyond the 45 most-used is tried before one player
                     beyond the 40 is allowed.
 13. sw_low_minutes  ON.   no lineup holds more than 2 players projected under 24 minutes (Stokastic's Mins), in the pile.
 14. sw_low_pick     OFF.  the same condition at the pick only (the mini-MAX's 150 spread among the pile lineups that pass).
 15. sw_bench_hold   ON.   at the pick: the mini-MAX's 150 hold lineups with two or more players not starting in no larger a share than the pile.
 16. sw_ls_size      ON.   each LineStar cut only on its slate sizes: the gap cut on 5 games or more, the Consistency cut on every slate size.
 17. sw_seats3       ON.   on a night the chop runs, on 5 games or more: the chop's three-seat lineups join its two-seat lineups in the pile.
 18. sw_night_kind   ON.   the night kind: switch 17's three-seat lineups join the pile only on a chop night with the core moved off the file's
                     most-used player (kind_seats3).  Off = the eleventh handover (switch 17 by slate size alone).
 19. sw_ceil_cap     ON.   the Ceiling cap: after every other cut, the pile's highest cap_share (0.30) by the eight Ceilings added is dropped, from the
                     top down, never under min_pile lineups.  Off = the twelfth handover.
 20. sw_stand        ON.   the stand, after the Ceiling cap: a pile lineup with two or more players from beyond the depth is dropped; then a player from
                     beyond the depth who fails the minutes read (not projected stand_minutes over his season minutes, or under stand_games games) is held
                     to stand_share of the pile.  Each step only if min_pile lineups stay.  Off = no such drop.
 21. sw_keep_both    ON.   protect both: on a chop night with the core still the file's own two players, a lineup that holds both is not chopped.
                     Off = every passing lineup is chopped.
 22. sw_win20        ON.   the 20-entry sets are drawn from the pile less its lowest Win% (the highest win20_keep share stays, never under win20_floor
                     lineups).  Off = each 20 is drawn from the whole pile.  Switches 20, 21 and 22 off = the thirteenth handover.
 23. sw_min_floor    ON.   the minutes floor: on a slate of mf_max_games (2) games or fewer, a pile lineup holding a player projected under mf_line (15)
                     minutes is dropped, after the stand, whole or not at all (never under min_pile lineups).  Off = the fourteenth handover.
 24. sw_two_low      ON.   two under 20: a pile lineup holding more than tl_max (1) players who average under tl_line (20) with no reason tonight (no
                     minutes jump, no new start) is dropped, after the minutes floor, whole or not at all.  Needs the record and the form
                     (Night(..., form={player: (last-10 minutes, starts in his last 5)})).  Off = the fifteenth handover.
 25, 26. not in this file (the seventeenth and eighteenth handovers; 26 is replaced by 30).
 27. sw_short        ON.   the short build: no chop and no cut; the pile is the passing lineups.  With 27 on, switches 3, 5, 8, 9, 17, 18, 19, 20, 21,
                     23 and 24 are off whatever RULES says.  Off = the sixteenth handover.
 28. sw_left_size    ON.   salary left by slate size: left_2 (500) on 2 games or fewer, left_3 (300) on 3, left_4 (200) on 4 or more; replaces max_left.
 29. sw_last_any     ON.   the last man: with 2 or more qualifying, every lineup holds at least one of them; not made (one or several) on a night he
                     would leave fewer than min_pile lineups.  Off = switch 2 as before (the most owned one, no floor).
 31. sw_big_stud     ON.   the big-slate studs: on big_games (8) games or more a file player priced big_stud_sal (8000) or more, in a game from the
                     lower half of the slate by total, never counts as beyond the depth.  Nothing under 8 games or with no totals.  Off = the nineteenth handover with the tool's random 150 (the tool as it runs, 03eddf6).
 30. sw_sheet_seat   ON.   the sheet seat: every lineup holds at least one player the night sheet reads "over the field" projected ss_own (10)% owned
                     or more; a seat player who is also a core player goes in every lineup.  Not made under min_pile lineups, or with no record or
                     no form.  Needs the record and the form.
The chop decision (chop tonight, or leave the file's lineups alone) is read the second handover's way whatever the switches say: see Night.chop_off.
Switches 3, 4 and 5 make the pile smaller.  One that would leave fewer than min_pile (150) lineups is not applied that night (Night.not_applied says so).

Everything the method does is in this one file and reads nothing else.  The logic of `passes`, `chop4`, `spread` and `outs_pass` is the logic that made
the report's numbers (Prototype/fill3/f2_build.py Night.valid and Night.chop, Prototype/truth/p5_stack.py spread, Prototype/truth/p4_swap.py _outs_at);
Prototype/truth/h_same.py proves that with the settings REPORT this file makes the report's pile lineup for lineup on all 40 nights.

  night = Night(projections_csv, lineups_csv)          the list, the most-used places, the core, the file's lineups, the passing lineups
  pile  = night.pile()                                 chop 4 on every passing lineup, same lineups kept once, in file order
  spread(night, pile, rng, 150)                        the 150, picked far apart
  draw(pile, rng, 20)                                  a 20, no spread
  outs_pass(night, lineup, new_projection, out, s)     after lock: ruled-out players replaced, nothing else moved
A lineup is a tuple of player numbers (indexes into night.keys); night.names(lineup) gives the names."""
import csv, re, os, sys, random, unicodedata, itertools, collections, functools
SEATS = ['PG', 'SG', 'SF', 'PF', 'C', 'G', 'F', 'UTIL']; PB = {'PG': 1, 'SG': 2, 'SF': 4, 'PF': 8, 'C': 16}; SLOTS = [1, 2, 4, 8, 16, 3, 12, 31]
ALIAS = {'alex sarr': 'alexandre sarr', 'gg jackson': 'gregory jackson', 'nic claxton': 'nicolas claxton'}
# The method as handed over.  Every number of the method is here.
RULES = dict(own_floor=0.5,      # the list: a file player projected UNDER this ...
             list_depth=70,      # ... AND placed BEYOND this on the most-used list is dropped
             under=5.0,          # "under 5% owned" = projected ownership strictly under this
             max_under=2,        # no more than this many of them
             max_left=300,       # salary left: this or less (so $49,700 to $50,000 used)
             cap=50000,
             depth=40,           # "beyond the 40 most-used" = place over this
             max_beyond=1,       # no more than this many of them (None = the condition is off)
             star=9000,          # a "$9,000 player" = price at or over this
             max_star=None,      # no more than this many of them (None = the condition is off; chop 4 then allows as many as the lineup had, or one)
             top8=False,         # old condition 4 (one of the 8 most-used): dropped
             top20=False,        # old condition 5 (two of the 20 most-used): dropped
             recheck_beyond=False,  # the 40 rule is tested on the file's lineup, before the chop, and not again after it (as counted in the report)
             pool=False,         # the sharp's sheet is not read
             # ---- the chop and the pile (added Dec 2 for First Place Back).  FIRST below = chop 4 as first handed over.
             piles=('chop',),    # what goes in the pile, in this order: 'file' = the passing lineups as the file has them; 'one' = one seat changed; 'chop' = two seats changed
             chop_within=8,      # a replacement must project no more than this many points under the player he replaces (None = no limit; the first handover had None)
             chop_protect=None,  # players the chop never takes out: None | 'core' (both core players) | 'own50' (anyone 50% owned or more) | 'night50' (the night's most-removed player, if he is 50% owned or more)
             skip_night50=True,  # True = no chop at all on a night whose most-removed player is 50% owned or more (the first handover had False)
             high_own=50.0,      # the "50% owned" of the two settings above
             pick='spread',      # the 150: 'spread' | 'random' | 'twin' (the spread, with a lineup and its chopped copy treated as the same lineup)
             # ---- the third handover's switches (Dec 3, Beyond The File).  Each is True / False by itself; all False = the second handover.
             sw_floor=True,      # 1. ON.  the list floor is floor_on in place of own_floor
             floor_on=0.75,
             sw_last_man=True,   # 2. ON.  the last man is in every lineup (nothing happens on a night when nobody meets the three numbers below)
             last_out=3,         #    his team has this many regulars out, or more
             last_price=5500,    #    he is priced this or less
             last_own=60.0,      #    he is projected this % owned or more (50 gives the same counts on the 41 nights; 40 is worse)
             sw_threes=True,     # 3. ON.  the threes cut on a chop night
             threes_max=5,       #    a lineup may hold this many threes the file never puts together (5 = the mild cut, handed over; 0 = every three already together, the strict cut; 10 does nothing)
             sw_none_beyond=True,   # 4. ON (as the tool runs it).  max_beyond becomes 0
             sw_top_half=False,  # 5. OFF.  the pile's top half by summed projection
             top_half_keep=0.5,
             min_pile=150,       # switches 3, 4 and 5: one that would leave the pile with fewer lineups than this is not applied that night
             sw_star_core=True,  # 6. ON.  the star-alone core: when one of the two core players reads "boosted", the core is the other one alone (needs the player record; without it nothing happens)
             star_line='proj',   #    'proj' = boosted is a projection of star_proj times his season average or more; 'rate' = under star_rate points a minute this season
             star_proj=1.25,     #    1.25 is how the tool runs it since Dec 3 (the fourth handover's file had 1.5; 1.5 is behind at every line on the 42 nights)
             star_rate=0.9,      #    the other line, its neighbour in the report (9 nights at 0.9, 24 at 1.0)
             star_games=3,       #    a player with fewer games this season than this has no record and never reads boosted
             # ---- the fifth handover (Dec 4, Check Our Work)
             sw_names=True,      # 7. ON.  the name match: a lineup-file name the projections file spells another way is matched (match_names); the DraftKings id, tip and seats are found the same way
             # ---- small slates.  Handed over EMPTY: a small slate runs like every other night (no version won on the 13 small nights).
             small_games=4,      #    a small slate = this many games or fewer (read from the projections file: its teams with a priced player, halved)
             small={},           #    settings that replace the ones above on a small slate only, for example dict(depth=30).  Empty = no difference
             # ---- the sixth handover (Dec 4, LineStar On The Stack): LineStar's projections file, an optional fourth input, read by two cuts of the pile
             sw_ls_cut=True,     # 8. ON.   the pile keeps the ls_cut_keep share of its lineups with the most projected ownership in Stokastic's favour (Stokastic's number less LineStar's, added over the eight)
             ls_cut_keep=2 / 3.0,
             sw_ls_cons=True,    # 9. ON (off up to the ninth handover).  then the pile keeps the ls_cons_keep share of its lineups with the lowest LineStar Consistency (added over the eight)
             ls_cons_keep=0.75,
             # ---- the seventh handover (Dec 4, Core Off The Chalk): the core moves off a very popular core player.  Reads Stokastic's file only.
             sw_chalk_core=True,  # 10. ON.  when one of the file's two core players is projected chalk_own % owned or more by Stokastic, he no longer counts as the core:
                                 #     every lineup must hold the OTHER core player (he is not taken out of the lineups; he only stops being enough by himself)
             chalk_own=65.0,     #     the line, in % projected owned by Stokastic (65 and over)
             sw_chalk_small=False,  # 11. OFF.  the same move on a small slate (small_games or fewer games).  Off = on a small slate the core is never moved by switch 10
             chalk_own_small=65.0,  #     the line on a small slate, when switch 11 is on
             # ---- the eighth handover (Dec 4, Depth By Pool Size): the depth rule on the nights the 40 cannot be applied.  Reads the same files.
             sw_depth_step=True,  # 12. ON.  when no player beyond the 40 most-used would leave fewer than min_pile lineups, no player beyond the depth_step
                                 #     most-used is tried first; only if that also leaves fewer than min_pile is one player beyond the 40 allowed (as before)
             depth_step=45,      #     the place tried (45 to 50 all win on the 42 nights; 44 is a trade, 55 is out)
             # ---- the ninth handover (Dec 5, Dead Players): a lineup may not lean on too many players who are not projected to play.  Reads the same files.
             sw_low_minutes=True,  # 13. ON.  no lineup holds more than low_allowed players under low_line in the column low_col; tested on the file's lineup and on
                                 #     every lineup the chop makes.  Not applied on a night it would leave fewer than min_pile lineups
             low_col='mins',     #     the column of the projections file: 'mins' (Mins) | 'proj' (Projection) | 'ceil' (Ceiling)
             low_line=24.0,      #     under this.  On the 43 nights 22, 23, 24, 25 and 26 minutes all win; 24 is the line the real top 20 separate on most
             low_allowed=2,      #     a lineup may hold this many (one allowed is a trade, none is out, three does next to nothing)
             sw_low_pick=False,  # 14. OFF.  the same condition at the pick only: the mini-MAX's 150 are spread among the pile lineups that pass
             sw_bench_hold=True, # 15. ON.  the bench hold, at the pick: the mini-MAX's 150 hold lineups with more than bench_allowed players not starting in
                                 #     no larger a share than the pile does (the spread lifts that share; the hold puts it back)
             bench_allowed=1,    #     a lineup with more than this many players not starting is the kind that is held (none allowed and two allowed are level)
             # ---- the tenth handover (Dec 5, LineStar Cuts By Slate Size): each LineStar cut only on the slate sizes it is set for.  Reads the same files.
             sw_ls_size=True,    # 16. ON.  the gap cut (switch 8) is made only on a slate of ls_min_games to ls_max_games games, the Consistency cut (switch 9)
                                 #     only from ls_cons_min_games to ls_cons_max_games.  Off = both cuts on every slate size (the ninth handover)
             ls_min_games=5,     #     the gap cut: a slate of this many games or more (the line: on the 43 nights off under 5 wins, on under 5 is a trade, 6 to 8 do next to nothing)
             ls_max_games=None,  #     the gap cut: and this many games or fewer (None = no top)
             ls_cons_min_games=0,   #  the Consistency cut: a slate of this many games or more (0 = every slate size, as handed over; 5 = only where the gap cut is made)
             ls_cons_max_games=None,  # the Consistency cut: and this many games or fewer (None = no top; 4 = small slates only)
             # ---- the eleventh handover (Dec 7, Learn The Swap From The Winners): the chop's three-seat lineups join its two-seat lineups.  Reads the same files.
             sw_seats3=True,     # 17. ON.  on a night the chop runs, every passing lineup is also chopped at three seats and those lineups join the pile after the
                                 #     two-seat ones (the same eight kept once); then the cuts and the picks as before.  Off = the tenth handover's pile
             seats3_min_games=5, #     only on a slate of this many games or more (0 = every slate size)
             seats3_max_games=None,  # and this many games or fewer (None = no top)
             # ---- the twelfth handover (Dec 7, What Kind Of Night Is Tonight): the night kind.  Reads the same files.
             sw_night_kind=True,  # 18. ON.  the build names tonight's kind (Night.night_kind) and the three-seat lineups of switch 17 join the pile only on the
                                  #     kinds listed in kind_seats3.  Off = the eleventh handover (the three-seat lineups by slate size alone)
             kind_seats3=('chop_moved',),  # the kinds whose build is the chop at two and three seats together: 'chop_moved' = the chop runs and the core has
                                  #     been moved off the file's most-used player.  ('chop_moved', 'chop_plain') = every chop night = the eleventh handover
             # ---- the thirteenth handover (Dec 7, Dropping Dead Lineups By Ceiling): the Ceiling cap.  Reads the projections file's Ceiling column, already read.
             sw_ceil_cap=True,   # 19. ON.  the last step of the pile: the lineups with the highest total of the eight Ceilings are dropped, cap_share of the pile
                                 #     counted from the top, never leaving fewer than min_pile.  Off = the twelfth handover
             cap_share=0.30,     # the share of the pile dropped from the top (rounded down).  0.30 is the share as shipped; every share from 0.05 to 1.0 (all the way
                                 #     down to min_pile lineups) was scored and is in the report
             # ---- the fourteenth handover (Dec 8, Core, Chalk And The File).  Reads the same files.
             sw_stand=True,      # 20. ON.  the stand, after the Ceiling cap: two or more from beyond the depth dropped, then the cap on a player from beyond the
                                 #     depth who fails the minutes read; each step only if min_pile lineups stay
             stand_share=0.15,   # the most of the pile (entering step 2) such a player may be in: lim = int(stand_share * that pile)
             stand_minutes=3.0,  # the minutes read: projected minutes this many or more over his season minutes a game passes
             stand_games=3,      # ... and only with this many games or more in the record
             sw_keep_both=True,  # 21. ON.  on a chop night with the core still the file's own two players, a lineup holding both is not chopped
             sw_win20=True,      # 22. ON.  each 20-entry set is drawn from the pile less its lowest Win%
             win20_keep=0.80,    # the share of the pile kept, highest Win% first, ties in pile order (0.85 and 0.75 were scored too: ahead at every line)
             win20_floor=40,     # never fewer than this many lineups to draw from
             sw_min_floor=True,  # 23. ON.  the last step of the pile on a short slate: a lineup holding a player projected under mf_line minutes is dropped
             mf_line=15.0,       # Stokastic's Mins; under this is under the floor (12 was scored too: the same way and smaller; 18 is behind at every line but one)
             mf_max_games=2,     # only on a slate of this many games or fewer (on 3 and 4 games the cut is level to behind; on 5 or more there is nothing to drop)
             sw_two_low=True,    # 24. ON.  the last step of the pile: a lineup holding more than tl_max under-20 players with no reason tonight is dropped
             tl_line=20.0,       # a season average under this = an under-20 player (18: nearly nothing; 22: ahead from 5th down, behind at the winner's line)
             tl_games=3,         # ... with this many games or more this season in the record (fewer: he is not counted)
             tl_max=1,           # a lineup may hold this many under-20 players with no reason (2, dropping only three or more: nothing)
             tl_jump=4.0,        # a reason: projected minutes this much or more over his last-10 minutes (the form)
             tl_role_games=5,    # a reason: marked starting, with this many games or more this season ...
             tl_role_starts=2,   # ... and this many starts or fewer in his last 5 (the form)
             sheet_own=20.0,     # the notes name every player projected this % owned or more (the sheet line; nothing else reads it)
             sw_short=True,      # 27. ON.  no chop, no cut: the pile is the passing lineups (SHORT_OFF are off whatever they say)
             sw_left_size=True,  # 28. ON.  salary left by slate size, in place of max_left:
             left_2=500,         #     ... on 2 games or fewer
             left_3=300,         #     ... on 3 games
             left_4=200,         #     ... on 4 games or more
             sw_last_any=True,   # 29. ON.  the last man: 2+ qualifying = at least one of them in every lineup; not made under min_pile lineups
             sw_sheet_seat=True, # 30. ON.  every lineup holds a player the night sheet reads over the field projected ss_own or more; core + seat = every lineup
             ss_own=10.0,        #     the seat line: projected owned, % (projections file)
             sw_big_stud=True,   # 31. ON.  on big_games games or more, a file player priced big_stud_sal or more in a low-total game never counts as beyond the depth
             big_low_total=True, #     only games in the lower half of the slate by total (LineStar's VegasTotals); False = every game (the twentieth, parked)
             big_games=8,        #     the slate size it starts at
             big_stud_sal=8000)  #     the price line
SWITCHES = ('sw_floor', 'sw_last_man', 'sw_threes', 'sw_none_beyond', 'sw_top_half', 'sw_star_core', 'sw_names', 'sw_ls_cut', 'sw_ls_cons', 'sw_chalk_core', 'sw_chalk_small', 'sw_depth_step', 'sw_low_minutes', 'sw_low_pick', 'sw_bench_hold', 'sw_ls_size', 'sw_seats3', 'sw_night_kind', 'sw_ceil_cap', 'sw_stand', 'sw_keep_both', 'sw_win20', 'sw_min_floor', 'sw_two_low', 'sw_short', 'sw_left_size', 'sw_last_any', 'sw_sheet_seat', 'sw_big_stud')
LS_SWITCHES = ('sw_ls_cut', 'sw_ls_cons')
SECOND = dict(RULES, **{k: False for k in SWITCHES})            # the second handover (NBA First Place Back Report 12-02): every switch off
# What the Ground Truths stack ran with (kept so the report's lineups can be made again and compared).
FIRST = dict(SECOND, chop_within=None, skip_night50=False)     # the first handover (NBA Stack Handover Report 12-02)
REPORT = dict(FIRST, top8=True, top20=True, pool=True)
def key(name):
    """a player's name as matched between files: lower case, accents dropped, full stops, apostrophes and hyphens dropped, spaces squeezed"""
    s = unicodedata.normalize('NFKD', name or '').encode('ascii', 'ignore').decode().lower(); s = re.sub(r"[.'’-]", '', s); return re.sub(r'\s+', ' ', s).strip()
def num(x):
    try: return float(str(x).replace('%', '').replace('$', '').replace(',', '').strip())
    except Exception: return 0.0
def rd(p): return open(p, encoding='utf-8-sig', errors='replace', newline='')
def numx(x):
    """a cell as a number; None when the cell is empty or the column is not in the file"""
    return num(x) if x is not None and str(x).strip() != '' else None
def read_proj(path):
    """the Stokastic projections file -> {key: name, team, opp, sal, pos (seat bits), proj, own, mins, ceil}.  Columns read: Player, Team, Opponent, Salary,
    Position, Projection (or 'Projected FP'), Ownership %, and for switches 13 and 14 Mins and Ceiling (None when the cell is empty)."""
    P = {}
    for r in csv.DictReader(rd(path)):
        nm = (r.get('Player') or '').strip()
        if not nm: continue
        pos = sum(PB.get(x.strip(), 0) for x in (r.get('Position') or '').replace(',', '/').split('/'))
        P[key(nm)] = dict(name=nm, team=(r.get('Team') or '').strip(), opp=(r.get('Opponent') or '').strip(), sal=num(r.get('Salary')), pos=pos, proj=num(r.get('Projection') if 'Projection' in r else r.get('Projected FP')), own=num(r.get('Ownership %')), mins=numx(r.get('Mins')), ceil=numx(r.get('Ceiling')),
                    start=None if r.get('Starting') is None else str(r.get('Starting')).strip().lower() == 'true')      # None = the file has no Starting column
    return P
def read_rows(path):
    """Stokastic's lineup file -> every row as (8 names as the seat cells write them, the Salary the row gives (0 if none), the same 8 players as the
    row's own 'Lineups' column writes them, or None if the file has no such column).  The seat cells (PG SG SF PF C G F UTIL) are DraftKings' spelling with a
    trailing '(id)', dropped here; the 'Lineups' column is Stokastic's own spelling, the projections file's, in the same order.  A row with an empty cell
    or a player twice is skipped."""
    L = []
    for r in csv.DictReader(rd(path)):
        names = [re.sub(r'\s*\(\d+\)\s*$', '', (r.get(s) or '')).strip() for s in SEATS]
        if not (all(names) and len(set(names)) == 8): continue
        own = [x.strip() for x in (r.get('Lineups') or '').split(',')]; L.append((names, int(round(num(r.get('Salary')))), own if (len(own) == 8 and all(own)) else None))
    return L
def read_lineups(path): return [row[0] for row in read_rows(path)]
SUFFIX = ('jr', 'sr', 'ii', 'iii', 'iv')
def read_linestar(path):
    """LineStar's projections file -> [(name as LineStar writes it, projected ownership %, salary, Consistency, the game's total)], one for each row, in the file's order.
    Columns read: Name, ProjOwn, Salary, Consistency.  No path, a file that is not there, or one without Name and ProjOwn -> [] (the LineStar switches then do nothing)."""
    if not path or not os.path.exists(path): return []
    out = []
    try:
        for r in csv.DictReader(rd(path)):
            nm = (r.get('Name') or '').strip()
            if nm:
                if 'ProjOwn' not in r: return []
                out.append((nm, num(r.get('ProjOwn')), num(r.get('Salary')), num(r.get('Consistency')), num(r.get('VegasTotals'))))
    except Exception: return []
    return out
LS_SUFFIX = SUFFIX + ('v',)
def match_linestar(P, rows):
    """LineStar's rows -> ({projections key: (LineStar's projected ownership, Consistency)}, {LineStar name matched another way: (projections name, how)}, the names not found).
    As written; then a known other spelling (ALIAS); then the same name without jr / sr / ii / iii / iv / v when ONE projections player has it; then, for a
    name still not found, the ONE projections player not yet matched with the same last name and the same price.  (Two rows for one player: the later row.)"""
    bare = lambda k: ' '.join(t for t in k.split() if t not in LS_SUFFIX); last = lambda k: (bare(k).split() or [''])[-1]; bk = collections.defaultdict(list)
    for k in P: bk[bare(k)].append(k)
    sal = {r[0]: r[2] for r in rows}; names = list(sal); J = {}; how = {}
    for nm in names:
        k = key(nm); r = known(k, P); h = None if r is None else 'as written' if r == k else 'known spelling'
        if r is None and len(bk.get(bare(k), [])) == 1: r, h = bk[bare(k)][0], 'suffix'
        J[nm] = r; how[nm] = h
    taken = {v for v in J.values() if v}
    for nm in names:
        if J[nm]: continue
        c = [q for q in P if q not in taken and last(q) == last(key(nm)) and abs(P[q]['sal'] - sal[nm]) < 1]
        if len(c) == 1: J[nm] = c[0]; how[nm] = 'last name and price'; taken.add(c[0])
    got = {}
    for nm, o, _, c, *v in rows:
        if J[nm]: got[J[nm]] = (o, c, v[0] if v else None)
    return got, {nm: (P[J[nm]]['name'], how[nm]) for nm in names if J[nm] and how[nm] != 'as written'}, [nm for nm in names if not J[nm]]
def game_of(p):
    """a projections player -> his game, 'AAA-BBB' (the two teams in order)"""
    a = (p.get('team') or '').strip().upper(); b = (p.get('opp') or '').replace('@', ' ').strip().upper(); b = b[2:].strip() if b.startswith('VS') else b
    return '-'.join(sorted((a, b))) if a and b else None
def game_totals(P, linestar):
    """switch 31: tonight's game totals from LineStar's VegasTotals -> {game: the middle value of its players' rows}"""
    got = match_linestar(P, linestar)[0] if linestar else {}; V = collections.defaultdict(list)
    for k, v in got.items():
        g = game_of(P[k])
        if g and v[2]: V[g].append(v[2])
    return {g: sorted(v)[len(v) // 2] for g, v in V.items()}
def low_games(totals):
    """the lower half of the games that have a total (rounded down; equal totals by the game's name)"""
    return set(sorted(totals, key=lambda g: (totals[g], g))[:len(totals) // 2])
def first_last(k):
    """a name's key -> (first name, last name), a trailing jr / sr / ii / iii / iv dropped"""
    w = k.split()
    while len(w) > 2 and w[-1] in SUFFIX: w.pop()
    return (w[0], w[-1]) if len(w) >= 2 else (k, '')
def known(k, P):
    """a name's key -> the key P holds the player under: as written, then the three known other spellings (ALIAS, either way round); None if neither"""
    if k in P: return k
    a = ALIAS.get(k, k)
    if a in P: return a
    for x, y in ALIAS.items():
        if y == k and x in P: return x
    return None
def match_names(P, rows):
    """The name match (switch sw_names).  -> ({lineup-file key: projections key}, {lineup-file key it could not match: why}, {lineup-file key: how it was matched}).
    A seat-cell name that the projections file does not hold as written, and that the three known spellings do not cover, is matched:
      A. BY THE SEAT (exact, nothing guessed).  The lineup file writes every lineup twice: the seat cells in DraftKings' spelling and the 'Lineups' column in
         Stokastic's own spelling, same order.  The name in the same place of the 'Lineups' column is the player, when the projections file holds that name
         and it is the same player in every row that holds the cell name.
      B. BY THE NAME AND THE PRICE (only when A finds nothing: a file with no 'Lineups' column).  The ONE projections player
         1. with the same last name (a trailing jr, sr, ii, iii, iv dropped) whose first name starts the same way: one first name begins the other
            (cam / cameron, nic / nicolas, alex / alexandre); if there is none, the same last name and first letter (gg / gregory); if there is none and the
            row salaries can be tested, the same last name whatever the first name (a nickname);
         2. that the lineup file does not already name (as written or by a known spelling);
         3. who has a price and a seat, and whose price makes the row's own Salary come out right in EVERY row that holds the name and gives a Salary
            (rows where another name is also not found are left out of this test).
    No such player, or two of them, or two file names landing on one player: no match; those rows are dropped as before and counts.json names them."""
    written = collections.Counter(key(n) for row in rows for n in row[0]); taken = {known(k, P) for k in written} - {None}; miss = [k for k in written if known(k, P) is None]; out = {}; why = {}; how = {}
    for k in sorted(miss):
        seat = collections.Counter()
        for names, sal, own in rows:
            if own is None: continue
            for n, o in zip(names, own):
                if key(n) == k: seat[known(key(o), P)] += 1
        if len(seat) == 1 and None not in seat and next(iter(seat)) not in taken: out[k] = next(iter(seat)); how[k] = "the seat (the file's own 'Lineups' column)"; continue
        f, l = first_last(k); cands = [c for c, p in P.items() if c not in taken and p['sal'] > 0 and p['pos'] and first_last(c)[1] == l and l]
        tested = any(sal > 0 and [key(n) for n in names].count(k) == 1 and all(known(key(n), P) for n in names if key(n) != k) for names, sal, own in rows)
        a = [c for c in cands if first_last(c)[0].startswith(f) or f.startswith(first_last(c)[0])] or [c for c in cands if first_last(c)[0][:1] == f[:1]] or (cands if tested else [])
        if not a: why[k] = 'no projections player with that last name and a first name that starts the same way'; continue
        ok = []
        for c in a:
            good = True
            for names, sal, own in rows:
                ks = [key(n) for n in names]
                if sal <= 0 or ks.count(k) != 1: continue
                oth = [known(x, P) for x in ks if x != k]
                if not all(oth): continue
                if int(round(sum(P[x]['sal'] for x in oth) + P[c]['sal'])) != sal: good = False; break
            if good: ok.append(c)
        if len(ok) == 1: out[k] = ok[0]; how[k] = 'the name and the price'
        else: why[k] = ('more than one player fits: ' + ', '.join(P[c]['name'] for c in ok)) if ok else ('the price does not fit the row salaries: ' + ', '.join(P[c]['name'] for c in a))
    dup = [c for c, n in collections.Counter(out.values()).items() if n > 1]
    for k in [k for k, c in out.items() if c in dup]: why[k] = 'two file names land on ' + P[out[k]]['name']; del out[k]; how.pop(k, None)
    return out, why, how
def dk_key(night, k, table):
    """the key a DraftKings table (ids, tips, seats) holds a projections player under: his projections name; with sw_names on, else the lineup file's own
    spelling of him (the lineup file writes DraftKings' names), else a known other spelling.  None if the table does not hold him."""
    if k in table or not night.R0.get('sw_names'): return k if k in table else None
    for s in night.spelled.get(k, ()):
        if s in table: return s
    return known(k, table)
def read_template(path):
    """the DraftKings entries file -> entries [(entry id, contest name, contest id, fee)], ids {key: 'Name (ID)'}, tip {key: minute of the day, Eastern},
    team_tip {team: minute}, dkpos {key: seat bits DraftKings lists}"""
    rows = list(csv.reader(rd(path))); ents = []; ids = {}; tip = {}; team_tip = {}; dkpos = {}; col = None
    for r in rows[1:]:
        if len(r) >= 4 and r[0].strip().isdigit(): ents.append((r[0].strip(), r[1].strip(), r[2].strip(), r[3].strip()))
        if col is None and 'Name + ID' in r: col = r.index('Name + ID'); continue
        if col is not None and len(r) > col + 6 and r[col].strip():
            k = key(r[col + 1]); ids.setdefault(k, r[col].strip()); dkpos.setdefault(k, sum(PB.get(x.strip(), 0) for x in (r[col + 3] or '').split('/')))
            m = re.search(r'(\w+)@(\w+) (\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d)(AM|PM)', r[col + 5] or '')
            if m:
                t = (int(m.group(6)) % 12 + (12 if m.group(8) == 'PM' else 0)) * 60 + int(m.group(7)); tip.setdefault(k, t)
                for tm in (m.group(1), m.group(2)): team_tip.setdefault(tm, t)
    return ents, ids, tip, team_tip, dkpos
@functools.lru_cache(maxsize=None)
def fits(ms):
    """can eight players with these seat bits fill PG SG SF PF C G F UTIL (one each)"""
    used = [False] * 8
    def rec(i):
        if i == 8: return True
        for s in range(8):
            if not used[s] and (ms[i] & SLOTS[s]):
                used[s] = True
                if rec(i + 1): return True
                used[s] = False
        return False
    return rec(0)
LOW_WORDS = {'mins': ('projected under {x:g} minutes', 'Mins'), 'proj': ('projected under {x:g} points', 'Projection'), 'ceil': ('with a Ceiling under {x:g}', 'Ceiling')}
def low_words(R): return 'players ' + LOW_WORDS[R.get('low_col', 'mins')][0].format(x=R.get('low_line', 24.0))
def low_values(night, col):
    """each player's number in the column the low rule reads (None = no number: never counted)"""
    if col == 'mins': return list(night.MINS)
    if col == 'ceil': return list(night.CEILV)
    if col == 'proj': return list(night.PJ)
    raise ValueError(col)
def core_pair(rows):
    """the two players together in the most lineups of the file.  A tie goes to the pair whose first lineup sits higher in the file, then to the pair
    first by name (the two keys sorted, compared as text).  rows = every lineup of the file as 8 keys."""
    cnt = collections.Counter(); first = {}
    for i, ks in enumerate(rows):
        for g in itertools.combinations(sorted(ks), 2):
            cnt[g] += 1
            if g not in first: first[g] = i
    top = max(cnt.values()); tied = [g for g, v in cnt.items() if v == top]; g = min(tied, key=lambda x: (first[x], x)); return list(g), top
class Night:
    def __init__(self, proj_path, lineup_path, rules=None, pool_names=None, regulars_out=None, record=None, linestar=None, _no_chalk=False, form=None, out_names=None, _no_seat=False, _no_last=False):
        """regulars_out = {team as the projections file writes it: how many of its regulars are out tonight} (only the last-man switch reads it)
        record = {player name: (games played this season before tonight, his average DraftKings points in them, his points a minute in them)} (only the star-alone switch reads it)
        linestar = read_linestar(LineStar's projections file) (only switches 8 and 9 read it; None or [] = no LineStar tonight)"""
        R0 = dict(RULES if rules is None else rules); P = read_proj(proj_path); self.games = len({p['team'] for p in P.values() if p['sal'] > 0 and p['team']}) // 2
        self.small = bool(R0.get('small')) and self.games <= R0.get('small_games', 4)       # a small slate with its own settings
        if self.small: R0 = dict(R0, **R0['small'])
        if R0.get('sw_short'): R0 = dict(R0, **{k: False for k in SHORT_OFF})   # switch 27: no chop, no cut
        self.SEATM = 0; self.seat_log = None; self.last_men = []; self.last_not_made = None; self.R0 = R0; R = dict(R0); self.paths = (proj_path, lineup_path); self.pool_names = pool_names; self.regulars_out = dict(regulars_out or {}); self.record = {key(n): tuple(v) for n, v in (record or {}).items()}; self.form = {key(n): tuple(v) for n, v in (form or {}).items()}; self.out_names = {str(t).strip().upper(): [str(x) for x in v] for t, v in (out_names or {}).items()}
        if R['sw_floor']: R['own_floor'] = R['floor_on']                 # switch 1
        if R['sw_none_beyond']: R['max_beyond'] = 0                      # switch 4
        self.left_log = dict(switch_on=bool(R0.get('sw_left_size')), games=self.games, max_left=R['max_left'])
        if R0.get('sw_left_size'): R['max_left'] = R0['left_2'] if self.games <= 2 else R0['left_3'] if self.games == 3 else R0['left_4']; self.left_log['max_left'] = R['max_left']   # switch 28
        self.R = R; self.P = P; rows = read_rows(lineup_path); raw = [row[0] for row in rows]
        self.name_rule, self.name_why, self.name_how = match_names(P, rows) if R0.get('sw_names') else ({}, {}, {})          # switch 7: {lineup-file key: projections key} found by the name match
        def pk(k):                                     # a lineup-file name to the projections file's player: as written, then the three known other spellings, then the name rule
            return known(k, P) or self.name_rule.get(k)
        ck, self.core_together = core_pair([[key(n) for n in lu] for lu in raw]); self.core_keys = [pk(k) for k in ck]
        L = [[pk(key(n)) for n in lu] for lu in raw]; self.skipped = sum(1 for lu in L if not all(lu)); self.file_rows = len(raw)
        self.spelled = {}; self.not_found = collections.Counter(); self.rule_rows = collections.Counter()     # how the lineup file spells each projections player when it is not his projections name; names not found (rows lost); rows the name rule kept
        for lu, ks in zip(raw, L):
            for n, k in zip(lu, ks):
                kn = key(n)
                if k is None: self.not_found[n] += 1
                elif kn != k:
                    if kn not in self.spelled.setdefault(k, []): self.spelled[k].append(kn)
                    if kn in self.name_rule: self.rule_rows[n] += 1
        L = [lu for lu in L if all(lu)]
        fc = collections.Counter(k for lu in L for k in lu); used = sorted(fc, key=lambda k: (-fc[k], P[k]['name'])); self.place = {k: i + 1 for i, k in enumerate(used)}; self.count = dict(fc); self.used = used
        keys = sorted(k for k, p in P.items() if p['sal'] > 0 and p['pos']); self.keys = keys; ix = {k: i for i, k in enumerate(keys)}; self.ix = ix; N = len(keys)
        self.SAL = [int(round(P[k]['sal'])) for k in keys]; self.PM = [P[k]['pos'] for k in keys]; self.OWN = [P[k]['own'] for k in keys]; self.PJ = [P[k]['proj'] or 0.0 for k in keys]; self.NAME = [P[k]['name'] for k in keys]; self.TEAM = [P[k]['team'] for k in keys]
        self.FR = [self.place.get(k) or 9999 for k in keys]
        big = bool(R0.get('sw_big_stud')) and self.games >= R0.get('big_games', 8)     # switch 31: the players the depth never counts as beyond it tonight
        self.TOTALS = game_totals(P, linestar) if big else {}; low = low_games(self.TOTALS); side = not R0.get('big_low_total', True); big = big and (side or bool(low))
        self.BIGSTUD = {i for i in range(N) if big and self.FR[i] < 9999 and self.SAL[i] >= R0.get('big_stud_sal', 8000) and (side or game_of(P[keys[i]]) in low)}
        self.big_stud_log = dict(switch_on=bool(R0.get('sw_big_stud')), games=self.games, big_games=R0.get('big_games', 8), price=R0.get('big_stud_sal', 8000), low_total_only=not side, totals=[[g, t, g in low] for g, t in sorted(self.TOTALS.items(), key=lambda x: (x[1], x[0]))], applied=big)
        self.U5 = [1 if self.OWN[i] < R['under'] else 0 for i in range(N)]; self.STAR = [1 if P[k]['sal'] >= R['star'] else 0 for k in keys]; self.B40 = [1 if self.FR[i] > R['depth'] and i not in self.BIGSTUD else 0 for i in range(N)]
        bit = lambda sel: sum(1 << i for i in range(N) if sel(i)); pool = {key(n) for n in (pool_names or [])} if R['pool'] else set(); self.pool = pool
        # switches 13 and 14: the players counted as low tonight (a projection over 0, and the column's cell a number under the line)
        self.MINS = [P[k].get('mins') for k in keys]; self.CEILV = [P[k].get('ceil') for k in keys]; self.LOWV = low_values(self, R.get('low_col', 'mins'))
        self.LOWM = bit(lambda i: self.PJ[i] > 0 and self.LOWV[i] is not None and self.LOWV[i] < R.get('low_line', 24.0)); self.low_on = False; self.low_log = None; self.low_pick_log = None
        # switch 15: the players the file marks as not starting (a projection over 0; nobody when the file has no Starting column)
        self.START = [P[k].get('start') for k in keys]; self.BENCHM = bit(lambda i: self.PJ[i] > 0 and self.START[i] is False); self.bench_log = None
        on_list = lambda i: (keys[i] in pool) or (self.FR[i] < 9999 and not (self.OWN[i] < R['own_floor'] and self.FR[i] > R['list_depth']))
        self.ALLOWM = bit(on_list); self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix); self.TOP8M = bit(lambda i: self.FR[i] <= 8); self.TOP20M = bit(lambda i: self.FR[i] <= 20); self.STARM = bit(lambda i: self.STAR[i]); self.B40M = bit(lambda i: self.B40[i])
        self.allowed = [i for i in range(N) if (self.ALLOWM >> i) & 1]; self.order = sorted(self.allowed, key=lambda i: (self.FR[i], self.NAME[i])); self.opos = {i: j for j, i in enumerate(self.order)}
        # ---- LineStar (switches 8 and 9): the file is matched whenever it is given; it is READ only by a LineStar switch that is on
        self.ls_rows = len(linestar or []); self.ls, self.ls_how, self.ls_missing = match_linestar(P, linestar) if linestar else ({}, {}, [])
        self.HAS = [k in self.ls for k in keys]; self.LO = [self.ls[k][0] if k in self.ls else self.OWN[i] for i, k in enumerate(keys)]; self.CONS = [self.ls[k][1] if k in self.ls else None for k in keys]
        self.ls_asked = [k for k in LS_SWITCHES if R0.get(k)]; self.ls_on = list(self.ls_asked) if self.ls else []
        self.ls_note = '' if not self.ls_asked else 'read' if self.ls_on else 'no LineStar file tonight (or none of its names found): the LineStar switches do nothing, the build is the build without them'
        self.file_core = list(self.core_keys); self.boosted = []        # switch 6: the core as the file gives it, and which of the two read boosted
        def bo(k):
            if not (R['sw_star_core'] and self.record): return False
            r = self.rec(k); i = ix.get(k)
            if not r or i is None or r[0] < R['star_games']: return False
            return bool(r[1] and self.PJ[i] >= R['star_proj'] * r[1]) if R['star_line'] == 'proj' else bool(r[2] is not None and r[2] < R['star_rate'])
        def next_pair(skip):                                             # the pair of players not skipped who are together in the most file lineups (ties: the pair met first in the file, then by name)
            c = collections.Counter(); first = {}
            for n_, lu in enumerate([x for x in L if all(k in ix for k in x)]):
                for g in itertools.combinations(sorted(k for k in lu if not skip(k)), 2):
                    c[g] += 1
                    if g not in first: first[g] = n_
            if not c: return None
            top = max(c.values()); return list(min((g for g, q in c.items() if q == top), key=lambda g: (first[g], g)))
        if R['sw_star_core'] and self.record:
            self.boosted = [k for k in self.core_keys if bo(k)]; strong = [k for k in self.core_keys if not bo(k)]
            if self.boosted and strong: self.core_keys = [strong[0]]
            elif self.boosted: self.core_keys = next_pair(bo)            # both boosted: the next pair among the players not boosted
            self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix)
        # switch 10 (the seventh handover): the core moves off a core player Stokastic projects chalk_own % owned or more.  The other core player alone; when
        # the other one is boosted (switch 6) or over the line too, the next pair of the file among players who are neither.
        # On a small slate (small_games or fewer) it acts only when switch 11 is on, at that slate's own line.
        self.chalk = []; self.core_no_chalk = list(self.core_keys); self.chalk_not_moved = None; self.chalk_small_off = []
        small_slate = self.games <= R0.get('small_games', 4); self.chalk_line = R.get('chalk_own_small', R.get('chalk_own')) if small_slate else R.get('chalk_own')
        if R0.get('sw_chalk_core') and not _no_chalk:
            y = self.chalk_line; pair = [k for k in self.file_core if k in ix]; over = [k for k in pair if self.OWN[ix[k]] >= y]
            if over and small_slate and not R0.get('sw_chalk_small'): self.chalk_small_off = list(over)      # over the line on a small slate with switch 11 off: said in the notes, nothing moves
            elif over:
                fl = lambda k: bo(k) or ((k in over) if k in pair else self.OWN[ix[k]] >= y); good = [k for k in pair if not fl(k)]; core = [good[0]] if good else (next_pair(fl) or pair)
                if sorted(core) != sorted(self.core_keys): self.chalk = list(over); self.core_keys = list(core); self.COREM = sum(1 << ix[k] for k in self.core_keys if k in ix)
        self.last_man = None; self.MUSTM = 0                             # switch 2: the file player, $5,500 or less, 60%+ projected, on a team with 3+ regulars out; the highest projected ownership (then the name)
        if R['sw_last_man'] and self.regulars_out:
            ro = {str(t).strip().upper(): int(n) for t, n in self.regulars_out.items()}
            c = [i for i in range(N) if self.FR[i] < 9999 and self.SAL[i] <= R['last_price'] and self.OWN[i] >= R['last_own'] and ro.get((self.TEAM[i] or '').strip().upper(), 0) >= R['last_out']]
            if c and _no_last: self.last_not_made = ([self.NAME[i] for i in sorted(c, key=lambda i: (-self.OWN[i], self.NAME[i]))], _no_last)   # switch 29: he would leave fewer than min_pile lineups
            elif c:
                self.last_man = min(c, key=lambda i: (-self.OWN[i], self.NAME[i])); self.MUSTM = 1 << self.last_man
                if R0.get('sw_last_any') and len(c) >= 2: self.last_men = sorted(c, key=lambda i: (-self.OWN[i], self.NAME[i])); self.MUSTM = sum(1 << i for i in c)   # switch 29: at least one of them
        self.FL = [tuple(ix[k] for k in lu) for lu in L if all(k in ix for k in lu)]; self.SEATM, self.seat_log = self._seat_read(_no_seat); self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]
        self.not_applied = []                                            # (switch, the lineups it would have left)
        # switch 12 (the eighth handover): when no player beyond the 40 most-used would leave fewer than min_pile lineups, no player beyond the depth_step
        # (45) most-used is tried BEFORE one player beyond the 40 is allowed.  It stands if it leaves min_pile or more; if not, the night is as before.
        self.depth_log = dict(file_players=len(self.used), depth=R['depth'], allowed=R['max_beyond'], lineups_at_depth=None, step_tried=None, lineups_at_step=None, stepped=False)
        if R0['sw_none_beyond']:
            n = len(self._parts_pile()); self.depth_log['lineups_at_depth'] = n
            if n < R['min_pile']:
                x = R0.get('depth_step') if R0.get('sw_depth_step') else None
                if x and x > R['depth']:
                    d0 = R['depth']; self._set_depth(x); n2 = len(self._parts_pile()); self.depth_log.update(step_tried=x, lineups_at_step=n2)
                    if n2 >= R['min_pile']: self.depth_log.update(stepped=True, depth=x)
                    else: self._set_depth(d0); self.not_applied.append(('depth_step', n2))
                if not self.depth_log['stepped']:
                    self.not_applied.append(('none_beyond', n)); R['max_beyond'] = R0['max_beyond']; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]; self.depth_log['allowed'] = R['max_beyond']
        self.depth_log['players_beyond'] = sum(1 for i in range(N) if self.FR[i] < 9999 and self.B40[i])
        if self.chalk:                                                   # switch 10 leaves fewer than min_pile lineups: the core is not moved tonight (the night is read again without it)
            n = len(self._parts_pile())
            if n < R['min_pile']:
                was = (list(self.chalk), list(self.core_keys)); self.__init__(proj_path, lineup_path, rules=rules, pool_names=pool_names, regulars_out=regulars_out, record=record, linestar=linestar, _no_chalk=True, form=form, out_names=out_names, _no_seat=_no_seat, _no_last=_no_last)
                self.not_applied.append(('chalk_core', n)); self.chalk_not_moved = was; return          # (the night read again has already taken the low-minutes step)
        self._low_step()
        mp = R['min_pile']
        if self.SEATM:                                                   # switch 30: not made on a night it would leave fewer than min_pile lineups (read again without it)
            n = len(self._parts_pile())
            if n < mp: self.__init__(proj_path, lineup_path, rules=rules, pool_names=pool_names, regulars_out=regulars_out, record=record, linestar=linestar, _no_chalk=_no_chalk, form=form, out_names=out_names, _no_seat=n, _no_last=_no_last); return
        if self.MUSTM and R0.get('sw_last_any'):                         # switch 29: the last man is not made on a night he would leave fewer than min_pile lineups
            n = len(self._parts_pile())
            if n < mp: self.__init__(proj_path, lineup_path, rules=rules, pool_names=pool_names, regulars_out=regulars_out, record=record, linestar=linestar, _no_chalk=_no_chalk, form=form, out_names=out_names, _no_seat=_no_seat, _no_last=n); return
    def _seat_read(self, no_seat):
        """switch 30, read after the core moves and before the passing lineups: tonight's seat players = the file players the night sheet reads "over the
        field" projected ss_own % owned or more (no figure counts as 0).  -> (the bit mask the conditions read, the log).  The mask is 0 when the switch
        is off, there is no record or no form, nobody is read, or no_seat (the lineups it would leave, under min_pile)."""
        R0 = self.R0; line = R0.get('ss_own', 10.0)
        L = dict(switch_on=bool(R0.get('sw_sheet_seat')), line=line, players=[], core_and_seat=[], applied=False, why_not=None)
        if not R0.get('sw_sheet_seat'): L['why_not'] = 'the switch is off'; return 0, L
        if not self.record or not self.form: L['why_not'] = ('no player record' if not self.record else 'no form') + ' was given, so nobody can be read'; return 0, L
        ix = {n: i for i, n in enumerate(self.NAME)}; seat = []; why = {}
        for r in sheet_rows(self, None):
            i = ix.get(r['player'])
            if i is None or self.FR[i] >= 9999: continue
            if r['read'] == 'over the field' and (r['projected_owned'] or 0) >= line: seat.append(i); why[i] = r['why']
        L['players'] = [[self.NAME[i], self.OWN[i] or 0.0, why[i], self.SAL[i]] for i in seat]
        L['core_and_seat'] = [self.NAME[i] for i in seat if (self.COREM >> i) & 1]
        if not seat: L['why_not'] = f'no file player is read over the field and projected {line:g}% owned or more'; return 0, L
        if no_seat: L['why_not'] = f'it would leave {no_seat} lineups, under {self.R["min_pile"]}'; return 0, L
        L['applied'] = True; return sum(1 << i for i in seat), L
    def _low_step(self):
        """switch 13 (the ninth handover): no lineup holds more than low_allowed players under low_line.  Read last, after the core and the depth are
        set as before.  It stands if it leaves min_pile lineups or more; if not, it is not applied tonight and the night is as before."""
        R = self.R; R0 = self.R0; N = len(self.keys); col = R.get('low_col', 'mins'); fl = [i for i in range(N) if (self.LOWM >> i) & 1]
        on_list = sorted((i for i in fl if (self.ALLOWM >> i) & 1), key=lambda i: (self.FR[i], self.NAME[i]))
        self.low_log = dict(switch_on=bool(R0.get('sw_low_minutes')), column=LOW_WORDS[col][1], line=R.get('low_line'), allowed=R.get('low_allowed'), column_in_the_file=any(v is not None for v in self.LOWV),
                            players_counted=len(fl), list_players_counted=[[self.NAME[i], self.LOWV[i]] for i in on_list], passing_before=len(self.passing), passing_fail=None, passing_after=None, lineups_left=None, applied=False)
        if not R0.get('sw_low_minutes') or not self.LOWM: return
        self.low_log['passing_fail'] = sum(1 for lu in self.passing if self.low_fails(lu))
        self.low_on = True; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]; n = len(self._parts_pile()); self.low_log.update(passing_after=len(self.passing), lineups_left=n)
        if n >= R['min_pile']: self.low_log['applied'] = True; return
        self.low_on = False; self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]; self.not_applied.append(('low_minutes', n))
    def bench_fails(self, lu):
        """does the lineup hold more than bench_allowed players the file marks as not starting (the kind of lineup switch 15 holds)"""
        return (self.mask(lu) & self.BENCHM).bit_count() > self.R.get('bench_allowed', 1)
    def low_fails(self, lu):
        """does the lineup hold more than low_allowed of tonight's low players"""
        return (self.mask(lu) & self.LOWM).bit_count() > self.R.get('low_allowed', 2)
    def _set_depth(self, x):
        """the depth rule read at another place: who stands beyond it, and the passing lineups counted again"""
        self.R['depth'] = x; n = len(self.keys); self.B40 = [1 if self.FR[i] > x and i not in self.BIGSTUD else 0 for i in range(n)]; self.B40M = sum(1 << i for i in range(n) if self.B40[i])
        self.steps = self.count_steps(); self.passing = [lu for lu in self.FL if self.passes(lu)]
    def rec(self, k):
        """a projections player's box-score record.  The box score may spell him another way (ESPN writes Cam Thomas for Cameron Thomas, Elijah Harkless for
        EJ Harkless): with sw_names on, his projections name, then the lineup file's spelling of him, then a known spelling, then the ONE record name no
        projections player has, with his last name and a first name that starts the same way (or the same first letter)."""
        r = self.record
        if k in r or not self.R0.get('sw_names'): return r.get(k)
        q = dk_key(self, k, r)
        if q is None:
            f, l = first_last(k); c = [x for x in r if x not in self.P and l and first_last(x)[1] == l]
            a = [x for x in c if first_last(x)[0].startswith(f) or f.startswith(first_last(x)[0])] or [x for x in c if first_last(x)[0][:1] == f[:1]]
            q = a[0] if len(a) == 1 else None
        return r.get(q) if q else None
    def mask(self, lu):
        m = 0
        for i in lu: m |= 1 << i
        return m
    def stars(self, lu): return sum(self.STAR[i] for i in lu)
    def why_not(self, lu, max_star='rule', beyond=True):
        """the conditions a lineup fails, in the order they are tested (empty = it passes)"""
        R = self.R; m = self.mask(lu); s = sum(self.SAL[i] for i in lu); f = []
        if m.bit_count() != 8: f.append('not 8 different players')
        if s > R['cap']: f.append('over the cap')
        if s < R['cap'] - R['max_left']: f.append('too much salary left')
        if sum(self.U5[i] for i in lu) > R['max_under']: f.append('too many under 5%')
        if m & ~self.ALLOWM: f.append('a player off the list')
        if not (m & self.COREM): f.append('no core player')
        if self.MUSTM and not (m & self.MUSTM): f.append('the last man is missing')
        if self.SEATM:                                                   # switch 30
            if not (m & self.SEATM): f.append('no sheet-seat player')
            ov = self.SEATM & self.COREM
            if ov and not (m & ov): f.append('the core-and-seat player is missing')
        if R['top8'] and not (m & self.TOP8M): f.append('none of the 8 most-used')
        if R['top20'] and (m & self.TOP20M).bit_count() < 2: f.append('under two of the 20 most-used')
        ms = R['max_star'] if max_star == 'rule' else max_star
        if ms is not None and (m & self.STARM).bit_count() > ms: f.append('too many $9,000 players')
        if beyond and R['max_beyond'] is not None and (m & self.B40M).bit_count() > R['max_beyond']: f.append(f"too many beyond the {R['depth']} most-used")
        if self.low_on and (m & self.LOWM).bit_count() > R['low_allowed']: f.append('too many ' + low_words(R))
        if not f and not fits(tuple(sorted(self.PM[i] for i in lu))): f.append('the seats do not fill')
        return f
    def passes(self, lu): return not self.why_not(lu)
    def count_steps(self):
        """lineups left after each condition in turn (for finding where a difference starts)"""
        R = self.R; left = list(self.FL); out = [('lineups in the file (rows read)', self.file_rows), ('with every player found in the projections file', len(left))]
        def step(lab, fn):
            nonlocal left
            left = [lu for lu in left if fn(lu)]; out.append((lab, len(left)))
        step('a core player', lambda lu: self.mask(lu) & self.COREM); step('no more than 2 under 5%', lambda lu: sum(self.U5[i] for i in lu) <= R['max_under'])
        step(f"${R['max_left']:,} or less left", lambda lu: R['cap'] - R['max_left'] <= sum(self.SAL[i] for i in lu) <= R['cap']); step('every player on the list', lambda lu: not (self.mask(lu) & ~self.ALLOWM))
        if self.MUSTM: step('the last man' if len(self.last_men) < 2 else 'one of the last men', lambda lu: self.mask(lu) & self.MUSTM)
        if self.SEATM: step('a sheet-seat player', lambda lu: self.mask(lu) & self.SEATM)
        if self.SEATM & self.COREM: step('the core-and-seat player', lambda lu: self.mask(lu) & self.SEATM & self.COREM)
        if R['top8']: step('one of the 8 most-used', lambda lu: self.mask(lu) & self.TOP8M)
        if R['top20']: step('two of the 20 most-used', lambda lu: (self.mask(lu) & self.TOP20M).bit_count() >= 2)
        if R['max_beyond'] is not None: step(f"no more than {R['max_beyond']} beyond the {R['depth']} most-used", lambda lu: sum(self.B40[i] for i in lu) <= R['max_beyond'])
        if R['max_star'] is not None: step('no more than one $9,000 player', lambda lu: self.stars(lu) <= R['max_star'])
        if getattr(self, 'low_on', False): step(f"no more than {R['low_allowed']} {low_words(R)}", lambda lu: (self.mask(lu) & self.LOWM).bit_count() <= R['low_allowed'])
        step('the seats fill', lambda lu: len(set(lu)) == 8 and fits(tuple(sorted(self.PM[i] for i in lu)))); return out
    def protected(self):
        """the players the chop never takes out, as a bit mask (see chop_protect)"""
        R = self.R; pr = R['chop_protect']
        if pr is None: return 0
        if pr == 'core': return self.COREM
        if pr == 'own50': return sum(1 << i for i in range(len(self.keys)) if self.OWN[i] >= R['high_own'])
        if pr == 'night50': t = self.most_removed(); return (1 << t) if (t is not None and self.OWN[t] >= R['high_own']) else 0
        raise ValueError(pr)
    def most_removed(self):
        """the player the plain chop (two seats, no limit, nobody protected) takes out of the most passing lineups; ties: the more used, then the name"""
        if not hasattr(self, '_mr'):
            c = collections.Counter()
            for lu in self.passing:
                lg = []; self.chop(lu, 2, lg, within=None, protect=0)
                for t, _ in lg: c[t] += 1
            self._mr = min(c, key=lambda i: (-c[i], self.FR[i], self.NAME[i])) if c else None
        return self._mr
    def chop(self, src, seats=2, log=None, within='rule', protect='rule'):
        """The chop: `seats` times over, the lineup's most-used player who can be changed is changed for the next player down the list who fits.
        -> the changed lineup (the new players in the old ones' places), or None if a change cannot be made (with a points limit: that change is skipped)."""
        if within == 'rule' and protect == 'rule' and self.keep_both_on() and (self.mask(src) & self.COREM) == self.COREM: return tuple(src)   # switch 21: a lineup holding both core players is not chopped
        R = self.R; ms = max(1, self.stars(src)) if R['max_star'] is None else R['max_star']; cur = list(src); new_in = set()
        within = R['chop_within'] if within == 'rule' else within; protect = self.protected() if protect == 'rule' else protect
        for _ in range(seats):
            done = False
            for t in sorted(cur, key=lambda i: (self.FR[i], self.NAME[i])):          # the lineup's players, most-used first
                if t in new_in or t not in self.opos or (protect >> t) & 1: continue   # a player just put in, or a protected player, is not changed
                for j in self.order[self.opos[t] + 1:]:                               # every list player below him, nearest first
                    if j in cur or (within is not None and self.PJ[j] < self.PJ[t] - within): continue
                    new = tuple(j if x == t else x for x in cur)
                    if not self.why_not(new, max_star=ms, beyond=R['recheck_beyond']):
                        if log is not None: log.append((t, j))
                        cur = list(new); new_in.add(j); done = True; break
                if done: break
            if not done:
                if within is not None: continue                                        # nobody inside the limit for any seat: that change is not made
                return None
        return tuple(cur)
    def chop4(self, src, log=None): return self.chop(src, 2, log)
    def ls_size_why(self, k):
        """switch 16: '' when the LineStar cut of switch k ('sw_ls_cut' or 'sw_ls_cons') may be made on tonight's slate size, else the words saying why not"""
        R = self.R0; g = self.games
        if not R.get('sw_ls_size'): return ''
        lo, hi = (R.get('ls_min_games'), R.get('ls_max_games')) if k == 'sw_ls_cut' else (R.get('ls_cons_min_games'), R.get('ls_cons_max_games'))
        if lo is not None and g < lo: return f'{g} games is under the {lo}-game line'
        if hi is not None and g > hi: return f'{g} games is over the {hi}-game top'
        return ''
    def pile(self):
        """The pile: the parts (see _parts_pile), then the cuts of switches 3 and 5, then the LineStar cuts (switches 8 and 9, each on its slate sizes by switch 16),
        then the Ceiling cap (switch 19, see _cap_plan), then the stand (switch 20, see _stand_plan), the last step before the pick."""
        R = self.R; out = self._parts_pile(final=True); self.pile_before_cuts = len(out); self.cuts = []; self.not_applied = [x for x in self.not_applied if x[0] in ('none_beyond', 'chalk_core', 'depth_step', 'low_minutes')]
        if R['sw_threes'] and [p for p, _ in self.parts] != ['file']:    # switch 3 (a night with no chop holds only file lineups, which all pass)
            T3 = self.file_threes(); out = self._cut(out, [sum(1 for t in itertools.combinations(sorted(lu), 3) if t not in T3) <= R['threes_max'] for lu in out], 'threes')
        if R['sw_top_half'] and out:                                     # switch 5
            v = [sum(self.PJ[i] for i in lu) for lu in out]; sv = sorted(v, reverse=True); line = sv[max(0, min(len(sv) - 1, int(round(R['top_half_keep'] * len(sv))) - 1))]
            out = self._cut(out, [x >= line for x in v], 'top_half')
        why = self.ls_size_why('sw_ls_cut') if 'sw_ls_cut' in self.ls_on else ''          # switch 16: the gap cut is not made on a slate size it is not set for
        if why and out: self.cuts.append(('ls_cut', len(out), len(out), 'not made: ' + why + ' (switch 16)'))
        if 'sw_ls_cut' in self.ls_on and out and not why:                # switch 8: Stokastic's projected ownership less LineStar's, added over the eight; the highest ls_cut_keep share stays
            g = [self.OWN[i] - self.LO[i] for i in range(len(self.keys))]; v = [sum(g[i] for i in lu) for lu in out]; sv = sorted(v, reverse=True); line = sv[max(0, min(len(sv) - 1, int(round(R['ls_cut_keep'] * len(sv))) - 1))]
            out = self._cut(out, [x >= line for x in v], 'ls_cut')
        why = self.ls_size_why('sw_ls_cons') if 'sw_ls_cons' in self.ls_on else ''        # switch 16: the same for the Consistency cut
        if why and out: self.cuts.append(('ls_cons', len(out), len(out), 'not made: ' + why + ' (switch 16)'))
        if 'sw_ls_cons' in self.ls_on and out and not why:               # switch 9: LineStar's Consistency added over the eight; the lowest ls_cons_keep share stays
            mv = [x for i, x in enumerate(self.CONS) if x is not None and self.FR[i] < 9999]; dflt = sum(mv) / len(mv) if mv else 0.0
            v = [sum((self.CONS[i] if self.CONS[i] is not None else dflt) for i in lu) for lu in out]; sv = sorted(v); line = sv[max(0, min(len(sv) - 1, int(round(R['ls_cons_keep'] * len(sv))) - 1))]
            out = self._cut(out, [x <= line for x in v], 'ls_cons')
        self.cap_log = self._cap_plan(out); keep = self.cap_log.pop('_keep', None)          # switch 19: read after every other cut
        if keep is not None:
            self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(out, keep) if k]; self.cuts.append(('ceil_cap', self.cap_log['pile_before'], len(out), ''))
        self.stand_log = self._stand_plan(out); keep = self.stand_log.pop('_keep', None)      # switch 20: read after the Ceiling cap
        if keep is not None:
            self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(out, keep) if k]; self.cuts.append(('stand', self.stand_log['pile_before'], len(out), ''))
        self.minfloor_log = self._floor_plan(out); keep = self.minfloor_log.pop('_keep', None)  # switch 23: read after the stand, the last step of the pile
        if keep is not None:
            self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(out, keep) if k]; self.cuts.append(('min_floor', self.minfloor_log['pile_before'], len(out), ''))
        self.two_low_log = self._two_low_plan(out); keep = self.two_low_log.pop('_keep', None)  # switch 24: read after the minutes floor, the last step of the pile
        if keep is not None:
            self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(out, keep) if k]; self.cuts.append(('two_low', self.two_low_log['pile_before'], len(out), ''))
        self.pile_twin = dict(zip(out, self.twin))                                            # switch 22 reads each pile lineup's file lineup from here
        return out
    def season_minutes(self, i):
        """player i's minutes a game this season, from the record the build is given (games, average DraftKings points a game, points a minute): the average
        over the points a minute.  None with no record, no games or no points a minute."""
        r = self.rec(self.keys[i])
        if not r or not r[0] or r[1] is None or not r[2] or r[2] <= 0: return None
        return r[1] / r[2]
    def stand_fails(self, i):
        """switch 20's minutes read.  True = player i FAILS it: no record, under stand_games games, no projected minutes, or projected minutes less than
        stand_minutes over his season minutes a game."""
        R = self.R; r = self.rec(self.keys[i]); sm = self.season_minutes(i)
        if not r or r[0] < R['stand_games'] or sm is None or self.MINS[i] is None: return True
        return self.MINS[i] - sm < R['stand_minutes']
    def _stand_plan(self, pile):
        """switch 20, the stand, on the pile as it stands after the Ceiling cap.  Two steps, each made whole or not at all (a step that would leave fewer
        than min_pile lineups is not made):
          1. a lineup holding two or more players from beyond tonight's depth (B40) is dropped;
          2. lim = int(stand_share * the pile entering step 2).  The players from beyond the depth in more than lim of its lineups who fail the minutes read
             (stand_fails), most-held first (then the name): for each, the lineups holding him are dropped from the END of the pile until lim are left.
        -> the log; with '_keep' (True = the lineup stays) only when lineups are dropped."""
        R = self.R; n = len(pile); mp = R['min_pile']
        L = dict(switch_on=bool(self.R0.get('sw_stand')), pile_before=n, two_made=False, two_dropped=0, two_why_not=None, limit=None, cap_made=False, cap_dropped=0, capped=[], cap_why_not=None, pile_after=n, applied=False)
        if not R.get('sw_stand'): L['two_why_not'] = L['cap_why_not'] = 'the switch is off'; return L
        held = [[i for i in lu if self.B40[i]] for lu in pile]; keep = [len(h) < 2 for h in held]; left = sum(keep)
        if left == n: L['two_why_not'] = 'no pile lineup holds two players from beyond the depth'
        elif left < mp: L['two_why_not'] = f'it would leave {left} lineups, under {mp}'; keep = [True] * n
        else: L.update(two_made=True, two_dropped=n - left)
        rows = [j for j in range(n) if keep[j]]; lim = int(R['stand_share'] * len(rows)); L['limit'] = lim; k2 = list(keep); capped = []
        cnt = collections.Counter(i for j in rows for i in held[j])
        for i, c in sorted(cnt.items(), key=lambda x: (-x[1], self.NAME[x[0]])):
            if c <= lim or not self.stand_fails(i): continue
            have = sum(1 for j in rows if k2[j] and i in held[j]); d = 0
            for j in reversed(rows):
                if have <= lim: break
                if k2[j] and i in held[j]: k2[j] = False; have -= 1; d += 1
            if d: capped.append(dict(player=self.NAME[i], lineups=c, dropped=d))
        left = sum(k2)
        if not capped: L['cap_why_not'] = f'no player from beyond the depth who fails the minutes read is in more than {lim} lineups'
        elif left < mp: L['cap_why_not'] = f'it would leave {left} lineups, under {mp}'; k2 = keep
        else: L.update(cap_made=True, cap_dropped=sum(keep) - left, capped=capped)
        L['pile_after'] = sum(k2); L['applied'] = L['pile_after'] < n
        if L['applied']: L['_keep'] = k2
        return L
    def _floor_plan(self, pile):
        """switch 23, the minutes floor, on the pile as it stands after the stand.  On a slate of mf_max_games games or fewer, a lineup holding a player
        Stokastic projects under mf_line minutes (the projections file's Mins; a player with no Mins counts as under) is dropped.  Made whole or not at
        all: if it would leave fewer than min_pile lineups it is not made.  -> the log; with '_keep' (True = the lineup stays) only when lineups are dropped."""
        R = self.R; n = len(pile); mp = R['min_pile']; line = R.get('mf_line', 15.0); mg = R.get('mf_max_games', 2)
        L = dict(switch_on=bool(self.R0.get('sw_min_floor')), line=line, max_games=mg, games=self.games, pile_before=n, players=[], dropped=0, pile_after=n, applied=False, why_not=None)
        if not R.get('sw_min_floor'): L['why_not'] = 'the switch is off'; return L
        if mg is not None and self.games > mg: L['why_not'] = f'the slate has {self.games} games, more than {mg}'; return L
        under = lambda i: (self.MINS[i] or 0.0) < line
        keep = [not any(under(i) for i in lu) for lu in pile]; left = sum(keep); cnt = collections.Counter(i for lu in pile for i in lu if under(i))
        L['players'] = [[self.NAME[i], self.MINS[i], c] for i, c in sorted(cnt.items(), key=lambda x: (-x[1], self.NAME[x[0]]))]
        if left == n: L['why_not'] = f'no pile lineup holds a player projected under {line:g} minutes'; return L
        if left < mp: L['why_not'] = f'it would leave {left} lineups, under {mp}'; return L
        L.update(applied=True, dropped=n - left, pile_after=left, _keep=keep); return L
    def form_of(self, k):
        """a projections player's form (last-10 minutes, starts in his last 5), found the way his record is (Night.rec)"""
        rc = self.record; self.record = self.form
        try: return self.rec(k)
        finally: self.record = rc
    def two_low_read(self):
        """switch 24's read of every player, from the record and the form -> {i: (under 20?, his reason tonight or '')}.  Under 20 = tl_games or more
        games in the record and an average under tl_line.  A reason = projected minutes tl_jump or more over his last-10 minutes ('minutes jump'), or
        marked starting with tl_role_games or more games and tl_role_starts or fewer starts in his last 5 ('new start')."""
        if not hasattr(self, '_tl'):
            R = self.R; out = {}
            for i, k in enumerate(self.keys):
                rc = self.rec(k); fm = self.form_of(k); g = (rc[0] or 0) if rc else 0; av = rc[1] if rc else None; m10, s5 = (fm[0], fm[1]) if fm else (None, None); why = []
                if self.MINS[i] and m10 is not None and self.MINS[i] - m10 >= R.get('tl_jump', 4.0): why.append('minutes jump')
                if self.START[i] is True and g >= R.get('tl_role_games', 5) and s5 is not None and s5 <= R.get('tl_role_starts', 2): why.append('new start')
                out[i] = (bool(g >= R.get('tl_games', 3) and av is not None and av < R.get('tl_line', 20.0)), ' + '.join(why))
            self._tl = out
        return self._tl
    def _two_low_plan(self, pile):
        """switch 24, two under 20, on the pile as it stands after the minutes floor.  A lineup holding more than tl_max under-20 players who have no
        reason tonight is dropped.  Made whole or not at all: if it would leave fewer than min_pile lineups it is not made.  Not made with no record or
        no form.  -> the log; with '_keep' (True = the lineup stays) only when lineups are dropped."""
        R = self.R; n = len(pile); mp = R['min_pile']; line = R.get('tl_line', 20.0); mx = R.get('tl_max', 1)
        L = dict(switch_on=bool(self.R0.get('sw_two_low')), line=line, max_in_a_lineup=mx, pile_before=n, players=[], with_a_reason=[], dropped=0, pile_after=n, applied=False, why_not=None)
        if not R.get('sw_two_low'): L['why_not'] = 'the switch is off'; return L
        if not self.record or not self.form: L['why_not'] = ('no player record' if not self.record else 'no form') + ' was given, so nobody can be read'; return L
        rd = self.two_low_read(); bad = lambda i: rd[i][0] and not rd[i][1]; cnt = collections.Counter(i for lu in pile for i in lu if rd[i][0]); av = lambda i: round(self.rec(self.keys[i])[1], 2)
        order = sorted(cnt.items(), key=lambda x: (-x[1], self.NAME[x[0]]))
        L['players'] = [[self.NAME[i], av(i), c] for i, c in order if bad(i)]; L['with_a_reason'] = [[self.NAME[i], av(i), rd[i][1], c] for i, c in order if not bad(i)]
        keep = [sum(1 for i in lu if bad(i)) <= mx for lu in pile]; left = sum(keep)
        if left == n: L['why_not'] = f'no pile lineup holds more than {mx} under-{line:g} player with no reason'; return L
        if left < mp: L['why_not'] = f'it would leave {left} lineups, under {mp}'; return L
        L.update(applied=True, dropped=n - left, pile_after=left, _keep=keep); return L
    def pair_unmoved(self):
        """True on a night the core is still the lineup file's own two players (neither stepped down, moved off or changed any other way)"""
        fm = sum(1 << self.ix[k] for k in self.file_core if k in self.ix); return fm == self.COREM and self.COREM.bit_count() == 2
    def keep_both_on(self):
        """switch 21: True when a lineup that holds both core players is not chopped tonight"""
        return bool(self.R.get('sw_keep_both')) and self.pair_unmoved()
    def win_map(self):
        """{the eight players of a file lineup (a frozenset of player numbers): its Win% in the lineup file (the highest if the eight are there twice)}.  A row
        is read the way read_rows reads it and its names are matched the way the file's lineups are.  self.win_seen = the file has a Win% column."""
        if getattr(self, '_win', None) is None:
            W = {}; seen = False
            for r in csv.DictReader(rd(self.paths[1])):
                names = [re.sub(r'\s*\(\d+\)\s*$', '', (r.get(s) or '')).strip() for s in SEATS]
                if not (all(names) and len(set(names)) == 8): continue
                seen = seen or (r.get('Win%') not in (None, ''))
                ks = [known(key(x), self.P) or self.name_rule.get(key(x)) for x in names]
                if not all(ks) or not all(q in self.ix for q in ks): continue
                f = frozenset(self.ix[q] for q in ks); w = num(r.get('Win%'))
                if f not in W or w > W[f]: W[f] = w
            self._win = W; self.win_seen = seen
        return self._win
    def _cap_plan(self, pile):
        """switch 19, the Ceiling cap: of the pile as it stands after every other cut, the lineups with the highest total of the eight players' Ceilings are
        dropped: cap_share of the pile (rounded down), counted from the top, never leaving fewer than min_pile lineups (it stops there).  Two lineups with the
        same total: the one later in the pile stays.  Not applied when the switch is off, when the pile holds min_pile lineups or fewer, or when a player in a
        pile lineup has no Ceiling in tonight's projections file.  -> the log; with '_keep' (True = the lineup stays) only when lineups are dropped."""
        R = self.R; n = len(pile); mp = R['min_pile']; s = R.get('cap_share', 0.30); want = int(s * n)
        L = dict(switch_on=bool(self.R0.get('sw_ceil_cap')), share=s, pile_before=n, wanted=want, dropped=0, pile_after=n, stopped_at_min_pile=False, lowest_dropped=None, highest_kept=None, applied=False, why_not=None)
        if not R.get('sw_ceil_cap'): L['why_not'] = 'the switch is off'; return L
        miss = sorted({self.NAME[i] for lu in pile for i in lu if self.CEILV[i] is None})
        if miss: L['why_not'] = 'no Ceiling in the projections file for ' + ', '.join(miss); return L
        k = min(want, max(0, n - mp)); L['stopped_at_min_pile'] = k < want
        if k <= 0: L['why_not'] = (f'the pile holds {n} lineups, {mp} or fewer' if n <= mp else 'the share rounds down to no lineup'); return L
        v = [sum(self.CEILV[i] for i in lu) for lu in pile]; order = sorted(range(n), key=lambda j: (-v[j], j)); drop = set(order[:k])
        L.update(applied=True, dropped=k, pile_after=n - k, lowest_dropped=round(v[order[k - 1]], 2), highest_kept=round(v[order[k]], 2), _keep=[j not in drop for j in range(n)]); return L
    def seats3_why(self):
        """switch 17: '' when the chop's three-seat lineups may join the pile on tonight's slate size, the words saying why not when they may not,
        None when the switch is off"""
        R = self.R0; g = self.games
        if not R.get('sw_seats3'): return None
        lo, hi = R.get('seats3_min_games'), R.get('seats3_max_games')
        if lo is not None and g < lo: return f'{g} games is under the {lo}-game line'
        if hi is not None and g > hi: return f'{g} games is over the {hi}-game top'
        if R.get('sw_night_kind') and self.night_kind() not in tuple(R.get('kind_seats3') or ()): return "the core has not been moved off the file's most-used player tonight"
        return ''
    def night_kind(self):
        """switch 18: tonight's kind, read before lock from the files the build already has (the lineup file, the projections file, the box-score inputs):
          'no_chop'     the chop decision says no chop tonight;
          'chop_moved'  the chop runs and the core has been moved off the file's most-used player (the player in the most lineups of the file is one of the
                        file's two core players, and the one-core rule or the chalk rule took him out of the core);
          'chop_plain'  the chop runs and the core has not been moved off the file's most-used player."""
        if self.chop_off(): return 'no_chop'
        moved = [k for k in self.file_core if k not in self.core_keys]
        return 'chop_moved' if (self.used and self.used[0] in moved) else 'chop_plain'
    def _parts_pile(self, final=False):
        """The pile before any cut, in the order of RULES['piles']: for each part in turn, every passing lineup in file order ('file' as it is, 'one' with one seat
        changed, 'chop' with two, 'chop3' with three); a lineup that cannot be changed is left out of that part; the same eight players are kept once (the first).
        final=True is the call pile() makes: only then does switch 17 add 'chop3' after 'chop' (a night the chop runs, on its slate sizes).  Every count the
        night makes while it is read (the depth step, the core move, the low-minutes rule: each asks how many lineups the pile would hold) is made with
        final=False, on the two-seat pile, exactly as in the tenth handover: the three-seat lineups never change one of those decisions.
        self.twin[k] = for pile lineup k, the passing lineup it came from (its number among the passing lineups)."""
        R = self.R; parts = list(R['piles'])
        if self.chop_off(): parts = ['file']
        elif final and self.seats3_why() == '' and 'chop' in parts and 'chop3' not in parts: parts.append('chop3')       # switch 17: three seats too, after the two-seat lineups
        seen = set(); out = []; self.twin = []; self.no_chop = 0; self.same = 0; self.parts = []
        for part in parts:
            n0 = len(out)
            for n_, lu in enumerate(self.passing):
                r = lu if part == 'file' else self.chop(lu, 1 if part == 'one' else 3 if part == 'chop3' else 2)
                if r is None: self.no_chop += 1; continue
                k = frozenset(r)
                if k in seen: self.same += 1; continue
                seen.add(k); out.append(tuple(r)); self.twin.append(n_)
            self.parts.append((part, len(out) - n0))
        return out
    def _cut(self, pile, keep, name):
        """a cut of the pile: the lineups marked True stay, in order.  A cut that would leave fewer than min_pile lineups is not made (a build always comes back whole)."""
        left = sum(1 for k in keep if k)
        if left < self.R['min_pile']: self.not_applied.append((name, left)); self.cuts.append((name, len(pile), len(pile), f'not made: it would leave {left}')); return pile
        self.twin = [t for t, k in zip(self.twin, keep) if k]; out = [lu for lu, k in zip(pile, keep) if k]; self.cuts.append((name, len(pile), len(out), '')); return out
    def file_threes(self):
        """every three players who are together in some lineup of the file, as sorted tuples of player numbers"""
        if not hasattr(self, '_t3'): self._t3 = {t for lu in self.FL for t in itertools.combinations(sorted(lu), 3)}
        return self._t3
    def plain(self):
        """the same night built the second handover's way (every switch off): the chop decision is read there"""
        if not any(self.R0[k] for k in SWITCHES if k != 'sw_names'): return self        # the name rule is how the file is read, not part of the method: the plain build reads the file the same way
        if not hasattr(self, '_plain'): self._plain = Night(self.paths[0], self.paths[1], rules=dict(self.R0, **{k: False for k in SWITCHES if k != 'sw_names'}), pool_names=self.pool_names)   # no switch reads regulars_out or record there
        return self._plain
    def chop_off(self):
        """The chop decision.  True = no chop tonight: the pile is the passing lineups as the file has them.  It is read on the second handover's build
        (the list at 0.5%, one player beyond the 40 allowed, no last man): the player the plain chop takes out of the most passing lineups THERE is
        high_own (50%) owned or more.  The switches change the list and the lineups, never this decision (that is how they were counted)."""
        if self.R0.get('sw_short'): return True                       # switch 27: no chop
        if not self.R['skip_night50']: return False
        P = self.plain(); t = P.most_removed(); return t is not None and P.OWN[t] >= self.R['high_own']
    def names(self, lu): return [self.NAME[i] for i in lu]
    def salary(self, lu): return sum(self.SAL[i] for i in lu)
    def seat(self, lu, tip=None, pm=None):
        """the eight in seat order PG SG SF PF C G F UTIL: each seat in turn takes the earliest-tipping player who can sit there and still lets the rest sit
        (so later tips fall to G, F and UTIL).  The checks compare players, not seats; the tool may seat its own way."""
        pm = pm or self.PM; tip = tip or {}; order = sorted(lu, key=lambda i: (tip.get(i, 0), self.NAME[i])); out = [None] * 8
        def rec(s, left):
            if s == 8: return True
            for i in left:
                if pm[i] & SLOTS[s] and fits_rest([pm[q] for q in left if q != i], s + 1):
                    out[s] = i
                    if rec(s + 1, [q for q in left if q != i]): return True
            return False
        return out if rec(0, order) else None
def fits_rest(ms, s):
    """can these players fill seats s..7"""
    used = [False] * 8
    def rec(i):
        if i == len(ms): return True
        for q in range(s, 8):
            if not used[q] and (ms[i] & SLOTS[q]):
                used[q] = True
                if rec(i + 1): return True
                used[q] = False
        return False
    return rec(0)
def spread(night, pile, rng, want=150, twin=None, flag=None, quota=0):
    """The 150, far apart.  The first is taken at random.  After that, every lineup not yet taken is scored by the most players it shares with any lineup
    already taken; one of the lineups with the lowest score is taken at random; repeat.  With `want` lineups or fewer in the pile: all of them, shuffled.
    Chance: rng.randrange(n) once, then rng.choice(candidates in pile order) for each further pick.
    twin (the 'twin' pick): twin[k] = the passing lineup pile lineup k came from; once a lineup is taken, every other lineup from the same passing lineup
    counts as sharing all 8 with it (it is taken only when nothing else is left at a lower score).
    flag, quota (the hold, switch 15): flag[k] = pile lineup k is the kind that is held.  The spread is the same until `quota` flagged lineups are in;
    after that the next lineup is taken from the lineups not flagged (lowest score among those, at random), while any are left.
    With quota 0 the first lineup is also taken from the lineups not flagged.  flag None = the spread as it always was, pick for pick."""
    n = len(pile); Pm = [night.mask(lu) for lu in pile]
    if n <= want: idx = list(range(n)); rng.shuffle(idx); return [pile[i] for i in idx]
    sib = {}
    if twin is not None:
        for k, t in enumerate(twin): sib.setdefault(t, []).append(k)
    if flag is not None and quota <= 0: ok = [i for i in range(n) if not flag[i]]; first = ok[rng.randrange(len(ok))] if ok else rng.randrange(n)
    else: first = rng.randrange(n)
    chosen = [first]; mx = [(m & Pm[first]).bit_count() for m in Pm]; mx[first] = 99; have = int(bool(flag[first])) if flag is not None else 0
    def mark(j):
        if twin is not None:
            for k in sib[twin[j]]:
                if mx[k] < 8: mx[k] = 8
    mark(first)
    while len(chosen) < want:
        cands = None
        if flag is not None and have >= quota:          # the hold: enough flagged lineups are in, so the next comes from the lineups not flagged
            el = [v for i, v in enumerate(mx) if v < 99 and not flag[i]]
            if el: lo = min(el); cands = [i for i, v in enumerate(mx) if v == lo and not flag[i]]
        if cands is None: lo = min(mx); cands = [i for i, v in enumerate(mx) if v == lo]
        j = rng.choice(cands); chosen.append(j); mj = Pm[j]; mx[j] = 99; have += int(bool(flag[j])) if flag is not None else 0
        for i in range(n):
            if mx[i] < 8:
                v = (Pm[i] & mj).bit_count()
                if v > mx[i]: mx[i] = v
        mark(j)
    return [pile[i] for i in chosen]
def win20_plan(night, pile):
    """switch 22: the pile lineups a 20-entry set is drawn from -> (their rows in the pile, in pile order; the log).  Each pile lineup's Win% is the Win% the
    lineup file gives the file lineup it came from (0 if the file gives none).  The rows are ordered by Win%, highest first, ties in pile order; the first
    kn = min(n, max(win20_floor, round(win20_keep * n))) are kept.  The whole pile when the switch is off, the lineup file has no Win% column, a lineup
    is not from tonight's pile, or kn is the whole pile."""
    R = night.R; n = len(pile); rows = list(range(n))
    L = dict(switch_on=bool(night.R0.get('sw_win20')), keep=R.get('win20_keep'), floor=R.get('win20_floor'), pile=n, drawn_from=n, dropped=0, applied=False, why_not=None, lowest_win_kept=None, highest_win_dropped=None)
    if not R.get('sw_win20'): L['why_not'] = 'the switch is off'; return rows, L
    W = night.win_map(); pt = getattr(night, 'pile_twin', None) or {}
    if not night.win_seen: L['why_not'] = 'the lineup file has no Win% column'; return rows, L
    if any(lu not in pt for lu in pile): L['why_not'] = "a lineup is not from tonight's pile"; return rows, L
    kn = min(n, max(int(R['win20_floor']), int(round(R['win20_keep'] * n))))
    if kn >= n: L['why_not'] = (f"the pile holds {n} lineups, {R['win20_floor']} or fewer" if n <= R['win20_floor'] else 'the share rounds to the whole pile'); return rows, L
    w = [W.get(frozenset(night.passing[pt[lu]]), 0.0) for lu in pile]; order = sorted(rows, key=lambda j: (-w[j], j))
    L.update(applied=True, drawn_from=kn, dropped=n - kn, lowest_win_kept=w[order[kn - 1]], highest_win_dropped=w[order[kn]]); return sorted(order[:kn]), L
def draw20(night, pile, rng, want=20):
    """A 20-entry set: `want` different lineups at random (draw) from the pile less its lowest Win% (switch 22, win20_plan).  With the switch off it is
    draw(pile, rng, want)."""
    rows, L = win20_plan(night, pile); return draw([pile[j] for j in rows], rng, want)
def win20_log(night, pile):
    """switch 22, for counts.json: the share kept, the pile, how many lineups each 20 is drawn from, the lowest Win% kept and the highest dropped, or why not"""
    return win20_plan(night, pile)[1]
def win20_note(night, pile):
    """one line for the notes, every night: what each 20-entry set is drawn from tonight"""
    L = win20_log(night, pile); head = '20-ENTRY SETS: '
    if not L['switch_on']: return head + 'the switch (22) is off: each 20 is drawn from the whole pile'
    if not L['applied']: return head + f"each 20 is drawn from the whole pile of {L['pile']}: {L['why_not']}. (switch 22)"
    return head + (f"each 20 is drawn from the {L['drawn_from']} pile lineups with the highest Win% in the lineup file ({L['keep']:.0%} of {L['pile']}, never under {L['floor']}); "
                   f"the lowest Win% kept is {L['lowest_win_kept']:g}, the highest dropped {L['highest_win_dropped']:g}; ties stay in pile order. The mini-MAX's 150 are picked from the whole pile. (switch 22)")
def draw(pile, rng, want=20):
    """A set with no spread: `want` different lineups of the pile at random (rng.sample), all of them if the pile is smaller"""
    return rng.sample(pile, min(want, len(pile)))
def pick150(night, pile, rng, want=150):
    """the mini-MAX set by RULES['pick']"""
    pk = night.R['pick']
    if pk == 'random': return draw(pile, rng, want)
    tw = night.twin if pk == 'twin' else None
    if night.R0.get('sw_low_pick') and night.LOWM and len(pile) > want:       # switch 14: the 150 are spread among the pile lineups that pass the low rule
        keep = [not night.low_fails(lu) for lu in pile]; ok = sum(keep); night.low_pick_log = dict(pile=len(pile), fail=len(pile) - ok, entries=want, applied=bool(want <= ok < len(pile)))
        if night.low_pick_log['applied']: pile = [lu for lu, k in zip(pile, keep) if k]; tw = [t for t, k in zip(tw, keep) if k] if tw is not None else None
    if night.R0.get('sw_bench_hold') and night.BENCHM and len(pile) > want:   # switch 15: the 150 hold bench-heavy lineups in no larger a share than the pile does
        flag = [night.bench_fails(lu) for lu in pile]; nb = sum(flag); quota = int(round(want * nb / float(len(pile))))
        night.bench_log = dict(pile=len(pile), such_lineups=nb, share=nb / float(len(pile)), entries=want, most_allowed=quota, in_the_set=None, applied=bool(nb))
        if nb:
            out = spread(night, pile, rng, want, twin=tw, flag=flag, quota=quota); night.bench_log['in_the_set'] = sum(1 for lu in out if night.bench_fails(lu)); return out
    return spread(night, pile, rng, want, twin=tw)
def contest_seed(seed, j): return seed * 100 + j        # j = the contest's place in the DraftKings entries file, from 1
def build(night, contests, seed, pile=None):
    """contests = [(name, entries)] in the order of the entries file -> {name: [lineup]}: over 20 entries = the spread; 20 or fewer = no spread.
    Each contest has its own chance (contest_seed), so the same lineup may be in more than one contest."""
    pile = night.pile() if pile is None else pile; out = {}
    for j, (name, n) in enumerate(contests, 1):
        rng = random.Random(contest_seed(seed, j)); out[name] = pick150(night, pile, rng, n) if n > 20 else draw(pile, rng, n)
    return out
# ---------------------------------------------------------------- after lock
def file_minute(path, default=None):
    """the time in a file's name ('7.19pm', '10:05pm') as a minute of the day, Eastern"""
    m = re.search(r'(\d{1,2})[.:](\d\d)\s?(am|pm)', os.path.basename(path).lower())
    return ((int(m.group(1)) % 12 + (12 if m.group(3) == 'pm' else 0)) * 60 + int(m.group(2))) if m else default
def newer_table(night, new_proj_path):
    """-> (every player's projection in the newer file, 0 if it does not list him; the players it rules out).
    Ruled out = a projection over 0 in the lock file, and the newer file does not list him or gives him 0 or less."""
    Q = read_proj(new_proj_path); pj = [(Q[k]['proj'] or 0.0) if k in Q else 0.0 for k in night.keys]; out = frozenset(i for i in range(len(night.keys)) if pj[i] <= 0 and night.PJ[i] > 0); return pj, out
def outs_pass(night, lu, pj, out, tip, s):
    """One pass at time s (the next tip after the newer file was saved).  Open = his tip is s or later.  Each open player of the lineup who is ruled out,
    highest lock projection first (then by name), is replaced by the open list player who is not in the lineup, not ruled out, has a projection over 0 in
    the newer file and leaves a legal lineup ($50,000 or less, the eight seats fill), taking the highest newer-file projection (ties: the cheaper, then
    the name).  Nobody fits: he stays.  Nothing else is changed.  -> (lineup, [(out, in)])"""
    cands = [i for i in night.allowed if tip.get(i) is not None and tip[i] >= s and i not in out and pj[i] > 0]; cands.sort(key=lambda i: (-pj[i], night.SAL[i], night.NAME[i])); lu = list(lu); log = []
    for a in sorted((i for i in lu if tip.get(i) is not None and tip[i] >= s and i in out), key=lambda i: (-night.PJ[i], night.NAME[i])):
        room = night.R['cap'] - sum(night.SAL[i] for i in lu) + night.SAL[a]; rest = [night.PM[i] for i in lu if i != a]
        for b in cands:
            if b in lu or night.SAL[b] > room: continue
            if fits(tuple(sorted(rest + [night.PM[b]]))): lu[lu.index(a)] = b; log.append((a, b)); break
    return tuple(lu), log
def depth_note(night):
    """one line for the notes: what depth was used tonight and why"""
    L = night.depth_log; R = night.R; R0 = night.R0; d0 = R0['depth']; fp = L['file_players']; mp = R['min_pile']
    if R['max_beyond'] is None: return f"DEPTH: no depth rule tonight (the file uses {fp} players)"
    if not R0['sw_none_beyond']: return f"DEPTH: {R['max_beyond']} player beyond the {d0} most-used allowed (switch 4 is off; the file uses {fp} players)"
    if L['stepped']:
        return (f"DEPTH: no player beyond the {L['depth']} most-used tonight. The file uses {fp} players; no player beyond the {d0} would leave {L['lineups_at_depth']} lineups, under {mp}, "
                f"so the {L['depth']} is tried before one deep player is allowed, and it leaves {L['lineups_at_step']} (switch 12)")
    if L['allowed']:
        tried = (f" and no player beyond the {L['step_tried']} would leave {L['lineups_at_step']}, both under {mp}" if L['step_tried'] else f", under {mp}" + ('' if R0.get('sw_depth_step') else ' (switch 12 is off)'))
        return f"DEPTH: one player beyond the {d0} most-used allowed tonight. The file uses {fp} players; no player beyond the {d0} would leave {L['lineups_at_depth']} lineups{tried}"
    if L['players_beyond'] == 0: return f"DEPTH: the {d0} rule removes nobody tonight: the file uses {fp} players, none beyond the {d0} most-used"
    return f"DEPTH: no player beyond the {d0} most-used tonight. The file uses {fp} players, so {L['players_beyond']} of them are out of every lineup; that leaves {L['lineups_at_depth']} lineups before the cuts"
def low_note(night):
    """one line for the notes: which players were counted as low tonight, and what the rule did"""
    L = night.low_log; R = night.R; R0 = night.R0; w = low_words(R); k = R.get('low_allowed'); mp = R['min_pile']; pk = night.low_pick_log
    if not R0.get('sw_low_minutes') and not R0.get('sw_low_pick'): return 'LOW MINUTES: switches 13 and 14 are off'
    if not L['column_in_the_file']: return f"LOW MINUTES: the projections file has no {L['column']} column tonight, so nobody is counted and nothing changes"
    who = ', '.join(f"{n} ({v:.1f})" for n, v in L['list_players_counted']) or 'nobody'; head = f"LOW MINUTES: {len(L['list_players_counted'])} list {w}: {who}. "
    if R0.get('sw_low_minutes'):
        if L['applied']: return head + f"No lineup may hold more than {k} of them: {L['passing_fail']} of the {L['passing_before']} passing lineups held more and are out, which leaves {L['lineups_left']} lineups before the cuts (switch 13)"
        if not night.LOWM: return head + 'Nothing changes (switch 13)'
        return head + f"NOT APPLIED tonight: no more than {k} of them in a lineup would leave {L['lineups_left']} lineups, under {mp}, so the night is built without the rule (switch 13)"
    if pk is None: return head + f"Switch 13 is off; at the pick (switch 14) nothing changed (the pile has no more lineups than the mini-MAX has entries, or no contest was spread)"
    if pk['applied']: return head + f"Switch 13 is off; at the pick (switch 14) the mini-MAX's {pk['entries']} are spread among the {pk['pile'] - pk['fail']} pile lineups that hold no more than {k} of them ({pk['fail']} of the pile's {pk['pile']} hold more)"
    return head + (f"Switch 13 is off; at the pick (switch 14) NOT APPLIED: only {pk['pile'] - pk['fail']} pile lineups hold no more than {k} of them, under the {pk['entries']} entries" if pk['fail'] else "Switch 13 is off; at the pick (switch 14) nothing changes: every pile lineup already passes")
def bench_note(night):
    """one line for the notes: the players the file marks as not starting tonight, and what the hold did at the pick"""
    R = night.R; R0 = night.R0; k = R.get('bench_allowed', 1); L = night.bench_log
    if not R0.get('sw_bench_hold'): return 'BENCH HOLD: switch 15 is off'
    if all(v is None for v in night.START): return 'BENCH HOLD: the projections file has no Starting column tonight, so nothing is held and nothing changes (switch 15)'
    on = sorted((i for i in night.allowed if (night.BENCHM >> i) & 1), key=lambda i: (night.FR[i], night.NAME[i])); who = ', '.join(night.NAME[i] for i in on) or 'nobody'
    head = f"BENCH HOLD: {len(on)} list players the file marks as not starting: {who}. "
    if L is None: return head + 'Nothing changed at the pick (the pile has no more lineups than the mini-MAX has entries, or no contest was spread) (switch 15)'
    if not L['applied']: return head + f"No pile lineup holds more than {k} of them, so nothing changes (switch 15)"
    return head + (f"{L['such_lineups']} of the pile's {L['pile']} lineups hold more than {k} of them ({100.0 * L['share']:.0f}%); the mini-MAX's {L['entries']} may hold no more than {L['most_allowed']} such lineups, "
                   f"the pile's own share, and hold {L['in_the_set']} (switch 15)")
def ls_size_words(R0, k):
    """the slate sizes the LineStar cut of switch k is made on, in words"""
    if not R0.get('sw_ls_size'): return 'every slate size, switch 16 being off'
    lo, hi = (R0.get('ls_min_games'), R0.get('ls_max_games')) if k == 'sw_ls_cut' else (R0.get('ls_cons_min_games'), R0.get('ls_cons_max_games'))
    lo = lo if lo and lo > 1 else None
    if lo is None and hi is None: return 'every slate size'
    if hi is None: return f'slates of {lo} games or more'
    if lo is None: return f'slates of {hi} games or fewer'
    return f'slates of {lo} to {hi} games'
def linestar_note(night):
    """one line for the notes (read it after night.pile()): how many games tonight, and for each LineStar cut whether it was made and why or why not"""
    R0 = night.R0; mp = night.R['min_pile']; head = f"LINESTAR: {night.games} games tonight. "
    if not night.ls_asked: return head + 'Both LineStar switches (8 and 9) are off: no cut is made'
    if not night.ls_on: return head + 'No LineStar file tonight (or none of its names found): no LineStar cut is made, and the build is the build with the LineStar cuts off'
    cl = {c[0]: c for c in night.cuts}; left = {x[0]: x[1] for x in night.not_applied}; out = []
    for k, n, w, sw in (('sw_ls_cut', 'ls_cut', 'The gap cut', 8), ('sw_ls_cons', 'ls_cons', 'The Consistency cut', 9)):
        if k not in night.ls_asked: out.append(f'{w} is off (switch {sw})'); continue
        on = f'{w} (made on {ls_size_words(R0, k)})'; why = night.ls_size_why(k); c = cl.get(n)
        if why: out.append(f'{on} NOT MADE: {why} (switch 16)')
        elif c is None: out.append(f'{on} NOT MADE: the pile is empty')
        elif str(c[3]).startswith('not made'): out.append(f"{on} NOT MADE: it would leave {left.get(n, 'too few')} lineups, under {mp}, so the pile stays at {c[1]}")
        else: out.append(f'{on} MADE: the pile goes from {c[1]} lineups to {c[2]} (switch {sw})')
    return head + '. '.join(out)
def stand_log(night):
    """switch 20, for counts.json (read it after night.pile()): each step made or why not, the lineups dropped, the players capped, the pile before and after"""
    return dict(getattr(night, 'stand_log', None) or dict(switch_on=bool(night.R0.get('sw_stand')), applied=False, two_why_not='the pile has not been made', cap_why_not='the pile has not been made'))
def stand_note(night):
    """one line for the notes, every night (read it after night.pile()): what the stand did tonight"""
    L = stand_log(night); head = 'THE STAND: '
    if not L.get('switch_on'): return head + 'the switch (20) is off: no lineup is dropped for a player from beyond the depth'
    if 'pile_before' not in L: return head + 'the pile has not been made'
    a = (f"{L['two_dropped']} of {L['pile_before']} lineups hold two or more players from beyond the depth and are dropped" if L['two_made'] else 'the two-player drop is NOT MADE: ' + str(L['two_why_not']))
    b = ('; '.join(f"{c['player']} fails the minutes read and is in {c['lineups']} lineups, over the limit of {L['limit']}: {c['dropped']} dropped" for c in L['capped']) if L['cap_made'] else 'The cap is NOT MADE: ' + str(L['cap_why_not']))
    return head + a[:1].upper() + a[1:] + '. ' + b + f". {L['pile_after']} lineups left. (switch 20)"
def minfloor_log(night):
    """switch 23, for counts.json (read it after night.pile()): the line, the slate's games, the players under the line in the pile (name, projected
    minutes, pile lineups), the lineups dropped, the pile before and after, or why it was not made"""
    return dict(getattr(night, 'minfloor_log', None) or dict(switch_on=bool(night.R0.get('sw_min_floor')), applied=False, why_not='the pile has not been made'))
def minfloor_note(night):
    """one line for the notes, every night (read it after night.pile()): what the minutes floor did tonight"""
    L = minfloor_log(night); head = 'MINUTES FLOOR: '
    if not L.get('switch_on'): return head + 'the switch (23) is off: no lineup is dropped for a player projected under the floor'
    if 'pile_before' not in L: return head + 'the pile has not been made'
    who = '; '.join(f"{n} ({'no minutes' if m is None else f'{m:g} min'}, {c} lineups)" for n, m, c in L['players'])
    if not L['applied']: return head + f"NOT MADE: {L['why_not']}." + (f" Under {L['line']:g} minutes in the pile: {who}." if who else '') + ' (switch 23)'
    return head + f"{L['dropped']} of {L['pile_before']} lineups hold a player projected under {L['line']:g} minutes and are dropped ({who}). {L['pile_after']} lineups left. (switch 23)"
def two_low_log(night):
    """switch 24, for counts.json (read it after night.pile()): the line, the under-20 players with no reason in the pile (name, average, pile lineups),
    the under-20 players with a reason (name, average, reason, pile lineups), the lineups dropped, the pile before and after, or why it was not made"""
    return dict(getattr(night, 'two_low_log', None) or dict(switch_on=bool(night.R0.get('sw_two_low')), applied=False, why_not='the pile has not been made'))
def two_low_note(night):
    """one line for the notes, every night (read it after night.pile()): what two under 20 did tonight"""
    L = two_low_log(night); head = 'TWO UNDER 20: '
    if not L.get('switch_on'): return head + 'the switch (24) is off: no lineup is dropped for holding two under-20 players with no reason'
    if 'pile_before' not in L: return head + 'the pile has not been made'
    who = '; '.join(f"{n} (averages {a:g}, {c} lineups)" for n, a, c in L['players'][:8]); ok = '; '.join(f"{n} ({w})" for n, a, w, c in L['with_a_reason'][:8])
    tail = (f" Under 20 with no reason, in the pile: {who}." if who else '') + (f" Under 20 with a reason, not counted: {ok}." if ok else '') + ' (switch 24)'
    if not L['applied']: return head + f"NOT MADE: {L['why_not']}." + tail
    return head + f"{L['dropped']} of {L['pile_before']} lineups hold more than {L['max_in_a_lineup']} under-20 player with no reason and are dropped. {L['pile_after']} lineups left." + tail
SHORT_OFF = ('sw_threes', 'sw_top_half', 'sw_ls_cut', 'sw_ls_cons', 'sw_seats3', 'sw_night_kind', 'sw_ceil_cap', 'sw_stand', 'sw_keep_both', 'sw_min_floor', 'sw_two_low')
def short_log(night):
    """switch 27 for counts.json: on or off, and the switches it holds off"""
    on = bool(night.R0.get('sw_short')); return dict(switch_on=on, switches_held_off=[k[3:] for k in SHORT_OFF] if on else [], passing=len(night.passing))
def short_note(night):
    if not night.R0.get('sw_short'): return 'SHORT BUILD: the switch (27) is off: the chop and the cuts run as their own switches say'
    return f"SHORT BUILD: no chop and no cut (switch 27): the pile is the {len(night.passing)} passing lineups as the file has them (the same eight kept once)."
def left_note(night):
    L = night.left_log
    if not L['switch_on']: return f"SALARY LEFT: ${night.R['max_left']:,} or less (switch 28 is off)"
    return f"SALARY LEFT: ${L['max_left']:,} or less on a {L['games']}-game slate (switch 28: $500 on 2 games or fewer, $300 on 3, $200 on 4 or more)"
def last_log(night):
    """switches 2 and 29 for counts.json"""
    N = night; return dict(switch_on=bool(N.R0.get('sw_last_man')), guards_on=bool(N.R0.get('sw_last_any')), last_man=(N.NAME[N.last_man] if N.last_man is not None else None),
                           one_of=[N.NAME[i] for i in N.last_men], not_made=(dict(players=N.last_not_made[0], lineups_it_would_leave=N.last_not_made[1]) if N.last_not_made else None))
def last_note(night):
    L = last_log(night)
    if L['not_made']: return f"LAST MAN: NOT MADE: {', '.join(L['not_made']['players'])} would leave {L['not_made']['lineups_it_would_leave']} lineups, under {night.R['min_pile']} (switch 29)."
    if L['one_of']: return f"LAST MAN: every lineup holds at least one of {', '.join(L['one_of'])} (switch 29: {len(L['one_of'])} qualify)."
    if L['last_man']: return f"LAST MAN: {L['last_man']} is in every lineup (switch 2)."
    return 'LAST MAN: nobody tonight.'
def big_stud_log(night, pile=None):
    """switch 31 for counts.json: who is let past the depth tonight, and his share of the pile"""
    L = dict(night.big_stud_log); c = collections.Counter(i for lu in (pile or []) for i in lu); n = float(len(pile)) if pile else 0.0
    L['players'] = [[night.NAME[i], night.SAL[i], round(night.OWN[i] or 0, 1), night.FR[i], round(100.0 * c[i] / n, 1) if n else None] for i in sorted(night.BIGSTUD, key=lambda i: (night.FR[i], night.NAME[i])) if night.FR[i] > night.R['depth']]
    return L
def big_stud_note(night, pile=None):
    L = big_stud_log(night, pile); head = 'BIG SLATE STUDS: '
    if not L['switch_on']: return head + 'the switch (31) is off'
    if not L['applied']: return head + (f"nothing tonight: {L['games']} games, under {L['big_games']} (switch 31)" if L['games'] < L['big_games'] else 'nothing tonight: no game totals in the LineStar file (switch 31)')
    lows = ', '.join(f"{g} {t:g}" for g, t, lo in L['totals'] if lo); where = f" in a low-total game ({lows})" if L['low_total_only'] else ''
    who = '; '.join(f"{n} (${s:,}, {o:g}% projected, place {p}" + (f", {h:g}% of the pile)" if h is not None else ')') for n, s, o, p, h in L['players'])
    return head + (f"on {L['games']} games a ${L['price']:,}+ player{where} does not count as beyond the {night.R['depth']} most-used: {who}." if who else f"{L['games']} games, and no ${L['price']:,}+ file player{where} stands beyond the {night.R['depth']} most-used.") + ' (switch 31)'
def seat_log(night):
    """switch 30 for counts.json"""
    return dict(getattr(night, 'seat_log', None) or dict(switch_on=False, applied=False, why_not='not read'))
def seat_note(night):
    L = seat_log(night); head = 'SHEET SEAT: '
    if not L.get('switch_on'): return head + 'the switch (30) is off'
    who = '; '.join(f"{n} ({o:.0f}%, {w})" for n, o, w, s in L['players'][:12])
    if not L['applied']: return head + f"NOT MADE: {L['why_not']}." + (f" Read over the field at {L['line']:g}% or more: {who}." if who else '') + ' (switch 30)'
    one = len(L['players']) == 1; cs = L['core_and_seat']
    return head + (f"every lineup holds {who} (the only seat player)." if one else f"every lineup holds at least one of: {who}.") + (f" {', '.join(cs)} {'is' if len(cs) == 1 else 'are'} also core: in every lineup." if cs else '') + ' (switch 30)'
def every_lineup(night, pile):
    """the players in every pile lineup (so in every lineup the build can pick), most owned first, and why -> [[name, projected owned, why]]"""
    N = night
    if not pile: return []
    c = collections.Counter(i for lu in pile for i in lu); full = sorted((i for i, k in c.items() if k == len(pile)), key=lambda i: (-(N.OWN[i] or 0), N.NAME[i])); out = []
    sm = getattr(N, 'SEATM', 0); seat_n = bin(sm).count('1')
    for i in full:
        w = []
        if (N.COREM >> i) & 1 and N.COREM.bit_count() == 1: w.append('the core is him alone' + (' (moved)' if N.core_keys != N.file_core else ''))
        if (N.COREM >> i) & 1 and (sm >> i) & 1: w.append('core and sheet seat')
        if N.MUSTM == (1 << i): w.append('the last man')
        if (sm >> i) & 1 and seat_n == 1: w.append('the only sheet-seat player')
        out.append([N.NAME[i], N.OWN[i] or 0.0, ' + '.join(w) or 'no rule: every passing lineup holds him'])
    return out
def every_note(night, pile):
    E = every_lineup(night, pile)
    if not E: return 'IN EVERY LINEUP: nobody tonight.'
    return 'IN EVERY LINEUP: ' + '; '.join(f"{n} ({o:.0f}%, {w})" for n, o, w in E) + '.'
SHEET_COLS = ['player', 'team', 'opponent', 'salary', 'projection', 'projected_minutes', 'projected_owned', 'starting', 'games', 'season_average', 'last10_minutes', 'starts_last5',
              'regulars_out_on_his_team', 'who_is_out', 'why', 'under_20', 'counted_by_switch_24', 'read', 'file_share', 'pile_share']
def sheet_rows(night, pile=None):
    """the night sheet: one row (SHEET_COLS) for every player with a projection over 0, most owned first.  Made from tonight's files, the record, the
    form and the regulars out; no step of the build reads it."""
    N = night; rd = N.two_low_read(); n = len(N.keys); fc = collections.Counter(i for lu in N.FL for i in lu); nf = float(len(N.FL)) or 1.0; pc = collections.Counter(i for lu in (pile or []) for i in lu); npl = float(len(pile)) if pile else 0.0
    rc = [N.rec(k) for k in N.keys]; fm = [N.form_of(k) for k in N.keys]; per = lambda i: (rc[i][1] / N.SAL[i] * 1000.0) if (rc[i] and rc[i][1] and N.SAL[i]) else None
    v = sorted(per(i) for i in range(n) if per(i) is not None and fc[i] and (N.MINS[i] or 0) >= 20); cheap_line = v[int(0.75 * (len(v) - 1))] if v else None
    ro = {str(t).strip().upper(): int(c or 0) for t, c in N.regulars_out.items()}; rows = []
    for i in sorted((i for i in range(n) if N.PJ[i] > 0), key=lambda i: (-(N.OWN[i] or 0), N.NAME[i])):
        t = (N.TEAM[i] or '').strip().upper(); no = ro.get(t, 0); cheap = per(i) is not None and cheap_line is not None and per(i) >= cheap_line; moved = bool(rd[i][1])
        why = (['teammate out'] if no else []) + ([rd[i][1]] if moved else []) + (['cheap for his average'] if cheap else [])
        rows.append(dict(player=N.NAME[i], team=N.TEAM[i], opponent=N.P[N.keys[i]].get('opp', ''), salary=N.SAL[i], projection=round(N.PJ[i], 2), projected_minutes='' if N.MINS[i] is None else N.MINS[i], projected_owned=N.OWN[i] or 0,
                         starting='' if N.START[i] is None else str(bool(N.START[i])).lower(), games=rc[i][0] if rc[i] else '', season_average='' if not rc[i] or rc[i][1] is None else round(rc[i][1], 2),
                         last10_minutes='' if not fm[i] or fm[i][0] is None else round(fm[i][0], 1), starts_last5='' if not fm[i] or fm[i][1] is None else fm[i][1], regulars_out_on_his_team=no, who_is_out=' | '.join(N.out_names.get(t, [])),
                         why=' + '.join(why), under_20='yes' if rd[i][0] else '', counted_by_switch_24='yes' if (rd[i][0] and not moved) else '', read='over the field' if (moved and not cheap) else 'under the field' if (cheap and not moved) else 'at the field',
                         file_share=round(100.0 * fc[i] / nf, 1), pile_share=round(100.0 * pc[i] / npl, 1) if npl else ''))
    return rows
def write_sheet(night, pile, path):
    """sheet.csv: the night sheet, one row a player"""
    rows = sheet_rows(night, pile)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=SHEET_COLS); w.writeheader()
        for r in rows: w.writerow(r)
    return rows
def sheet_note(night, pile=None):
    """one line for the notes, every night: every player projected sheet_own (20)% owned or more, why, and the sheet's read"""
    out = []
    for r in sheet_rows(night, pile):
        if r['projected_owned'] < night.R.get('sheet_own', 20.0): continue
        w = r['why'] or 'the projection alone'
        if r['who_is_out'] and 'teammate out' in w: w = w.replace('teammate out', 'teammate out: ' + r['who_is_out'].replace(' | ', ', '))
        out.append(f"{r['player']} {r['projected_owned']:.0f}% ({w}; {r['read']})")
    return 'SHEET (sheet.csv; players projected 20% owned or more, why, and the read): ' + ('; '.join(out) or 'nobody tonight')
def keep_log(night):
    """switch 21, for counts.json (read it after night.pile()): whether the core is still the file's own two players, whether the chop ran, and how many
    passing lineups hold both and were not chopped"""
    on = bool(night.R0.get('sw_keep_both')); un = night.pair_unmoved(); chop = any(str(p).startswith('chop') for p, _ in getattr(night, 'parts', []))
    both = sum(1 for lu in night.passing if (night.mask(lu) & night.COREM) == night.COREM) if un else 0; ap = on and un and chop and both > 0
    why = None if ap else ('the switch is off' if not on else 'the core is not the file\'s own two players tonight' if not un else 'no chop tonight: the file\'s lineups go in as they are' if not chop else 'no passing lineup holds both')
    return dict(switch_on=on, core_is_the_files_pair=un, chop_tonight=chop, applied=ap, passing_lineups_holding_both_not_chopped=both if ap else 0, passing_lineups=len(night.passing),
                file_core=[night.P[k]['name'] for k in getattr(night, 'file_core', [])], core=[night.P[k]['name'] for k in night.core_keys], why_not=why)
def keep_note(night):
    """one line for the notes, every night (read it after night.pile())"""
    L = keep_log(night); head = 'PROTECT BOTH: '
    if not L['switch_on']: return head + 'the switch (21) is off: every passing lineup is chopped on a chop night'
    if not L['applied']: return head + f"not applied tonight: {L['why_not']}. (switch 21)"
    return head + (f"the core is still the file's own two players ({' + '.join(L['core'])}): {L['passing_lineups_holding_both_not_chopped']} of {L['passing_lineups']} passing lineups hold both and go into the pile as they are; "
                   "the rest are chopped. Nobody is forced in. (switch 21)")
def cap_log(night):
    """switch 19, for counts.json (read it after night.pile()): the share, the pile before and after, how many lineups the cap dropped, tonight's cap (the
    lowest total dropped) and the highest total kept, whether it stopped at min_pile, or why it was not made"""
    return dict(getattr(night, 'cap_log', None) or dict(switch_on=bool(night.R0.get('sw_ceil_cap')), applied=False, why_not='the pile has not been made'))
def cap_note(night):
    """one line for the notes, every night (read it after night.pile()): tonight's cap and how many lineups it dropped"""
    L = cap_log(night); mp = night.R['min_pile']; head = 'CEILING CAP: '
    if not L['switch_on']: return head + 'the switch (19) is off: no lineup is dropped for its Ceiling total'
    if not L['applied']: return head + f"NOT MADE: {L['why_not']} (switch 19)"
    pct = f"{100 * L['share']:g}%"; stop = f" It stopped at {mp} lineups: the top {pct} would be {L['wanted']}." if L['stopped_at_min_pile'] else ''
    tie = ' (two lineups tie at the cap: the one later in the pile stays)' if L['lowest_dropped'] == L['highest_kept'] else ''
    return head + (f"the pile's top {pct} by the eight Ceilings added is dropped. Tonight's cap is {L['lowest_dropped']:.2f}: {L['dropped']} of {L['pile_before']} lineups total that or more and are dropped{tie}; "
                   f"the highest kept is {L['highest_kept']:.2f}; {L['pile_after']} lineups left.{stop} (switch 19)")
def kind_log(night):
    """switch 18, for counts.json (read it after night.pile()): tonight's kind, how it was read, and the build that kind gets"""
    R0 = night.R0; k = night.night_kind(); P = night.plain(); t = P.most_removed(); nm = lambda key: night.P[key]['name']; p = dict(night.parts); three = 'chop3' in p
    moved = [x for x in night.file_core if x not in night.core_keys]; mu = night.used[0] if night.used else None
    words = {'no_chop': 'a no-chop night', 'chop_moved': "a chop night with the core moved off the file's most-used player", 'chop_plain': "a chop night with the core not moved off the file's most-used player"}[k]
    build = 'the passing lineups as the file has them, no chop' if k == 'no_chop' else 'the chop at two and three seats together' if three else 'the chop at two seats'
    return dict(switch_on=bool(R0.get('sw_night_kind')), kind=k, kind_words=words, build=build, games=night.games, chop_tonight=(k != 'no_chop'), most_used_player=(nm(mu) if mu is not None else None),
                file_core=[nm(x) for x in night.file_core], core_tonight=[nm(x) for x in night.core_keys], core_moved_off=[nm(x) for x in moved], chop_would_take_most=(P.NAME[t] if t is not None else None),
                his_projected_owned=(round(P.OWN[t], 1) if t is not None else None), three_seat_kinds=list(R0.get('kind_seats3') or ()), three_seats_added=three)
def kind_note(night):
    """one line for the notes, every night (read it after night.pile()): tonight is X, so the build is Y"""
    L = kind_log(night); k = L['kind']
    if k == 'no_chop': x = f"a no-chop night (the player the chop would take most, {L['chop_would_take_most']}, is projected {L['his_projected_owned']}% owned)"
    elif k == 'chop_moved': x = f"a chop night with the core moved off the file's most-used player ({L['most_used_player']})"
    else: x = f"a chop night with the core not moved off the file's most-used player ({L['most_used_player']})"
    y = L['build']
    if k == 'chop_moved' and not L['three_seats_added']: why = night.seats3_why(); y += f" (the three-seat lineups are not added: {why or 'switch 17 is off'})"
    return f'TONIGHT: tonight is {x}, so the build is {y}' + ('' if L['switch_on'] else ' (the night-kind switch, 18, is off: the three-seat lineups go by slate size alone)')
def seats3_log(night):
    """switch 17, for counts.json (read it after night.pile()): whether the three-seat lineups joined the pile tonight and how many"""
    R0 = night.R0; p = dict(night.parts); why = night.seats3_why(); chop = not night.chop_off()
    return dict(switch_on=bool(R0.get('sw_seats3')), games=night.games, games_line=[R0.get('seats3_min_games'), R0.get('seats3_max_games')], chop_tonight=chop, added_tonight='chop3' in p,
                two_seat_lineups=p.get('chop', 0), three_seat_lineups_added=p.get('chop3', 0), not_added_because=(None if 'chop3' in p else 'the switch is off' if why is None else 'no chop tonight' if not chop else why or None))
def seats3_note(night):
    """one line for the notes (read it after night.pile()): whether the chop's three-seat lineups joined the pile tonight, how many, and why or why not"""
    L = seats3_log(night); lo, hi = L['games_line']; on = 'on ' + (f'{lo} games or more' if lo else 'every slate size') + (f', up to {hi}' if hi is not None else ''); head = f"THREE SEATS: {night.games} games tonight. "
    if not L['switch_on']: return head + 'The switch (17) is off: the pile holds the two-seat chop only'
    if not L['chop_tonight']: return head + f'The three-seat lineups ({on}) NOT ADDED: no chop tonight (the chop decision)'
    if not L['added_tonight']: return head + f"The three-seat lineups ({on}) NOT ADDED: {L['not_added_because']} (switch 17)"
    return head + f"The three-seat lineups ({on}) ADDED: {L['three_seat_lineups_added']} lineups with three seats changed joined the {L['two_seat_lineups']} with two, before the cuts (switch 17)"
def next_tip(tips, t):
    """the first tip time after minute t (None if every game has tipped)"""
    later = sorted({v for v in tips if v is not None and v > t}); return later[0] if later else None
