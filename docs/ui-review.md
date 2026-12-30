# Meaning view: review of options and filters

**This page has three parts,** newest first: the third pass on what was added since, the second on the new layout, the first on the old layout.

# Third pass: right-click, idle turn, neighbours, saved groups, Space

Seen on a build of main `3d6ea1d7` with the renderer changes of this branch. Mostly at 1280 x 900; neighbours and two of the Space experiments also at 390 x 800.

**In short:** the new parts work together, and no script errors appeared. Saved groups are the strongest addition. What needs work is mostly in Space, where two controls do nothing for much of their range.

## Worth fixing now

| | Steps | What happened | Severity | Fix | Where |
|---|---|---|---|---|---|
| T1 | Click a show and keep the mouse still. | The side panel opens, the map narrows, and the hover card of some other show opens over it: 5 of 6 quick clicks on main. | broken | **Fixed on this branch:** 0 of 6. Nothing is hovered until the mouse has moved 4 pixels. | `lib3d` |
| T2 | Pin a show and move the neighbours slider to 60. | When the map comes to rest, its own titles lie across the names of the knots. [picture](ui-review/13-titles-across-knots.png), main on the left | broken | **Fixed on this branch.** | `lib3d` |
| T3 | Space, Turn the axes: drag Radius from the left. | "0 shows" for the first 60% of the slider; then 7, 28, 73, 150. | broken | Let the slider count shows, 5 to 150, as in Meaning. | `space/index.js` |
| T4 | Space, Flows: press Play. | The drift stops. The slider stays at 0 and the button still says Play. A second press starts the drift again. | broken | In Flows, let Play run the slider, or hide it and keep only "Drift". | `space/flows.js` |
| T5 | Space: right-click a show. | Nothing. In Meaning the same show offers eleven actions. | confusing | `ctx.menu.at('show', id, x, y)` from the stage. The shared actions then come by themselves. | `space/stage.js` |

## Judgement

- **The radius number.** "25 shows within 0.85" means nothing to a reader. Write "25 nearest shows" and keep 0.85 for the "calculated" note.
- **The neighbours slider has no label,** only a name for screen readers, and unlike everything else that is on, neighbours have no chip. The one way off is in the Add menu or by right-click. Put a × beside the slider.
- **150 neighbours is a pile of names.** Stop at about 60, or name only the nearest 30.
- **Two vocabularies.** Space says "Layer: Whole, Theme" where Meaning says "Placed by: whole story, about". Use Meaning's words in both.
- **Space, Turn the axes:** the pinned show is centred, so the cloud is cut off at the top while the lower third stays empty. Shift the picture so that both fit.
- **Space, the honest sentence** ("0 of the 12 shows drawn nearest …") is the most useful line on the page. At 900 high it is cut in half by the edge of the screen.
- **Space on a phone:** the last two experiments are out of sight to the right, with no sign that the row scrolls. The question line takes two lines above the picture.

## Polish

- Filters lists "Genre" twice when the map is coloured by genre, and the × still touches the "Shows" box.
- A group kept with BBC on and then set to "only these" gives two chips, "BBC" and "BBC (filter)". Offer to swap the filter for the group.
- A saved group's card says "Open Our Friends in the North in Space". Say why that show: "Open its most typical show in Space".
- "Read 1 groups" after an import.

## Checked, and fine

- **Right-click:** shows, groups, border regions, axis words, slate bubbles, myth regions, knots and the empty map each open their own menu with fitting actions. Reached by the menu key; for the pointer, the hit test is the same one. I did not go through the lines of the key or the chips.
- **Idle turn in Meaning:** it starts once a show is pinned, holds while a menu is open, and the choice survives a reload. About 50 frames a second here, with neighbours on.
- **Neighbours** follow a change of layer.
- **Saved groups:** kept a border region (703 shows) and a filter (509), showed only these, combined the two (86), coloured by one. The address opened the same 86 in a fresh browser. Export and import carried a group over.
- **Space:** all five experiments draw. Focus, the pin search and Between two work, and Back undoes a pin.

Not tried: a real phone, a screen reader, or whether the calculated statements in Space are right.

# Second pass: the new layout

Seen at 1280 x 900 and 390 x 800 on a build of main (`1d23db7b`) with the renderer changes of this branch: every menu, the chips, the phone's bar and sheets, borders, Compare, the slate bubble, and switching each off again. The context menu and the idle turn were tested in a trial copy, because the view does not offer them yet.

**In short:** all twelve faults are fixed, and the new layout works. The map now fills most of the screen at both sizes, and everything switched on shows as a chip. What is left is mostly small.

## Worth fixing now

| | Steps | What happened | Severity | Fix | Where |
|---|---|---|---|---|---|
| N1 | Theme groups on. Open Look, then click the × of the "groups" chip, or "Clear all". | The menu closes and nothing else happens. A second click works. | broken | Pressing outside the menu redraws the chips before the click arrives, so the clicked button is gone. Close the menu on `click` instead, or do not redraw the chips when only the menu closes. | `bar.js` |
| N2 | Zoom in with Links on. | No links at all; they came back only from afar. | broken | **Fixed**, and in main. | `lib3d` |
| N3 | Groups on, 1280 wide. | The legend covers show names and the axis word "romantic". [picture](ui-review/12-legend-over-names.png), before and after | confusing | **Ready on this branch:** `sky.avoid(key)`. It needs one call. | `lib3d`, then `wide.js` |
| N4 | Add: choose a slate, remove its chip, then tick "Run through the years". | Years opens on 2026 with everything already there, not on 1990. The slate left its year behind. | confusing | Clear `wide.year` when the slate lent the years. | `wide.js` |
| N5 | Analyse: Borders, then Nothing. | The map stays flat, though it was 3D before. A "flat" chip appears that nobody asked for. | confusing | Go back to 3D if Borders was what flattened it, as the slate already does with the years. | `wide.js` |
| N6 | Open a menu with the keyboard, press Escape. | Focus falls to the page, so Tab starts from the top. | broken for keyboard users | Give focus back to the button that opened it. | `bar.js` |

## Polish

- **Filters:** the "Shows" row is narrower than the rows below, because the × pushes it in.
- **Bar with a card open:** "Placed by" and "Colour" lose their labels, and values are cut to "what drives each". Shorter names would help: opening, kind, drive, question, theme.
- **Phone chips** run off the right edge without a sign, and "Clear all" is the last of them. Put it first, or fade the edge.
- **Phone Compare:** the right-hand name wraps under the slider, so the slider seems to have one end.
- **Phone slate:** the bubble's map is 280 high, and the second slate's numbers are out of sight below. Start with the numbers folded.
- **Phone touch sizes:** the "?" is 26 x 26, "more" 39 x 26, and the top bar's buttons 33 to 36 high. The rest reach 44.
- **Myths:** region names still pile up in the middle of the map. Show the six largest, and the others on zoom.
- **After pinning,** the map narrows under a still mouse, and the hover card of some other show can open over the pinned one.
- **An unknown slate in the address** (`f.wide.b1=zzz`) makes a chip "slate: ZZZ". Every other unknown value is ignored.

## The twelve faults

| | Now | Checked by |
|---|---|---|
| F1 filter while zoomed | fixed | zoomed to the upper left, only the 24: 22 of 24 named in the frame |
| F2 colour by network | fixed | Groups on, then network: menu, dots and legend agree |
| F3 legend and cards out of sight | fixed | legend on the map; a group's card opens in the side panel |
| F4 borders during Compare | fixed | borders and myths wait; their chips are struck through, and they return afterwards |
| F5 pinned show lost | fixed | Severance stayed in the frame through three layers while zoomed |
| F6 Compare with the current layer | fixed | Compare is cleared, and so is the address |
| F7 no shows match | fixed | message on the map, with "Clear the filters" |
| F8 focus after a change | fixed for the controls | menus: see N6 |
| F9 links slider from afar | fixed | clear difference between its two ends |
| F10 Year in the top bar | fixed | appears only when colouring by feeling |
| F11 borders on a scale | fixed | regions in light and dark blue, like the dots |
| F12 unknown values in the address | fixed | eight tried; all opened |

Of the judgements, these were taken up: the grouping, one choice behind the dots, chips, the legend on the map, sheets on the phone, the glide between layers, the words, and the counts in the colour menu.

## New in the renderer, waiting to be offered

- **Idle turn** (`sky.idle`): 7.5 degrees a second. It stops at once under a hand and resumes after 1.5 seconds. It was still in flat view, in Compare, while years play, with a menu open, and under reduced motion.
- **Context menu** (`onmenu`): right-click, long press and the menu key report the right label. A right-drag still moves the map, and a long press neither turns it nor pins.
- **Keys on the map:** arrows go from label to label, Enter opens one, + and - zoom. This answers the first pass's point that the map could not be used by keyboard.
- **Titles drawn by others** (`over`, `labels.quiet`): for neighbours in Meaning. They can be tapped like any label, and the map's own titles step back and keep clear of them.

Not tried in this pass: the Space tab, a real phone, a screen reader, and speed (the container imitates a graphics card).

# First pass: the old layout

Seen in a browser at 1280 x 900 and 390 x 800 (touch), first on main `fdb2377f`, then again on main `b3805ea0`, which added the grouped colour menu, the myth controls and the Space tab. Everything below was present on `b3805ea0` unless it says otherwise. The Space tab was not reviewed. **Fault** means it reproduces with the steps given. **Judgement** means it works as built and I think it should change. Causes in brackets come from reading the code; no fix was tried.

## The five things most worth fixing

1. **A filter chosen while zoomed in can leave an empty map** (F1). Nothing says why, or that Reset view brings the shows back.
2. **The colour menu can say one thing while the map shows another** (F2). With Theme on Groups, or any Compare on, choosing "network" does nothing except change the menu's text.
3. **What explains the picture is below the edge of the screen** (F3). The colour legend, the number of shows and the card that opens when a group is tapped are all under the map.
4. **Compare moves the shows but not what lies behind them** (F4). At the UMAP end, the boundaries are still those of PCA.
5. **There are too many equal controls** (J1). Thirteen with search and Reset view, sixteen with Myths on, plus Filters. On a phone with Myths on, opening View leaves just over a quarter of the screen for the map.

What works: titles stay readable in the person's own test (Network BBC, Genre drama: 258 shows) under every Theme and every Picture. All four Themes draw correctly with network, kind of network, genre, cluster, lead feeling, wonder and warmth. The Compare animation and Years playing with a filter and Links on both work. No script errors appeared in normal use.

### Already fixed

Whatever was drawn behind the dots stayed after it was switched off: Groups, Density, Night, Links and Boundaries, with no Layer change needed. It was reported early, and main now clears it (`43630135`). I repeated Groups, Density and Night to Plain, Links off, and Boundaries then 3D: all clear.

## Faults

| | Steps | What happened | Expected | Severity | Fix |
|---|---|---|---|---|---|
| F1 | Zoom in towards the upper left with the wheel. Filters: Shows, only the 24. | A blank map. The 24 are outside the frame. [picture](ui-review/01-filter-while-zoomed-blank.png) | To see what I filtered for. | broken | After a filter changes, if few or none of the remaining shows are in the frame, glide to fit them. |
| F2 | Theme Groups, then Colour by network. The same with any Compare on. | The menu reads network. Dots and legend stay coloured by cluster. Choosing genre and then network makes the menu jump back to cluster. [picture](ui-review/02-menu-says-network-map-shows-groups.png) | Colour by network. | broken | "network" is stored as an empty value, and Groups and Compare read empty as "cluster" (`byNow`). Store it as `net`; apply cluster only when nothing was chosen. |
| F3 | Open the page. Look for the colour legend. Then Theme Groups and tap a group name. | At 1280 x 900 the map ends at 880 and the colour legend starts at about 917. The group's card opens at 1001, so the tap seems to do nothing. On the phone the legend is also below the screen. [picture](ui-review/05-first-open-legend-cut.png) | Legend beside the picture, and a visible answer to a tap. | broken for the tap, confusing for the rest | Put the legend in a corner of the map. Open group, axis and myth cards in the side panel, where a show's card already opens. |
| F4 | Show flat, Colour by genre, Boundaries between the colours, Compare with picture: UMAP. Drag the slider to the end. | Shows move to UMAP; regions and lines stay where PCA had them, and many shows sit in the wrong region. Myth diamonds stay put too. [picture](ui-review/03-compare-end-old-boundaries.png) | Boundaries that belong to the picture shown. | broken | Turn Boundaries and Myths off during a layer or picture comparison, with a line saying so. |
| F5 | Find Severance (the map zooms in). Layer to Hook. | The pinned show is outside the frame. Its card is still open. Genre happened to keep it in view. [picture](ui-review/04-pinned-show-out-of-frame.png) | The pinned show stays in sight. This is also the best way to understand a layer. | broken | After a change of Layer or Picture, glide so the pinned show is in the frame. |
| F6 | Compare with layer: Hook. Then set Layer to Hook. | Compare reads "nothing", but colours stay on cluster and the address keeps `vs=l:hook`. The same with Compare UMAP then Picture UMAP. Choosing "nothing" by hand clears it. | Compare off, colours back. | confusing | Clear `vs` when Layer or Picture becomes the thing compared with. |
| F7 | Shows: only the 24, Network: BBC. | Empty axes. "0 shows by the whole concept" is below the screen. With Groups and Compare on as well, the frame is entirely white. | A message on the map. | confusing | On the map: "No shows match BBC and only the 24", with a button to clear the filters. |
| F8 | Use the keyboard to change any menu or tick box. | Focus drops to the page body, so the next Tab starts again from the top. | Focus stays on the control. | broken for keyboard users | The bar is rebuilt on every change. `redraw()` in `core/dom.js` already keeps focus by `data-k`; use it here. |
| F9 | Links on, unzoomed. Move "Fewer / more links" to the end. | No visible change (0.003% of the map's pixels). Zoomed in, it works. | A visible change, or no slider. | confusing | Let it set the number of bundles from afar, or disable it with "zoom in to use". |
| F10 | Change the top bar's Year from 2026 to 2019. | Nothing on the map changes: 0% of pixels under network and Years. Under lead feeling only a few of the 24 dots change (0.02%). | Either an effect or no control. Next to a tick box called Years it is very easy to take for it. | confusing | Hide it in Meaning, or show it only when colouring by feeling. |
| F11 | Boundaries between the colours, Colour by first year. | Dots run light to dark blue; the regions are blue and orange, and the legend has no orange. [picture](ui-review/06-boundaries-on-a-scale.png) | Regions in the colours of the dots. | confusing | Tint the regions with the two ends of the scale. |
| F12 | Open an address with an unknown value, such as `f.wide.by=joy` or `f.wide.vs=p:zzz`. | The view does not open: "Cannot read properties of undefined (reading 'slice')". Unknown layers, themes and filters are ignored safely. | The default. | polish now, broken once an option is renamed | Treat unknown `by` and `vs` values as not set. |

## Each control alone

| Control | Clear name? | Visible effect? | Explained? |
|---|---|---|---|
| Find a show | yes | yes; zooms in and pins | "Not on this map yet" is good |
| Reset view | half; see S1 | yes | no |
| Picture | no: PCA and UMAP are jargon | yes | below the screen |
| Layer | no; see J2 | yes | only "shows by hook" |
| Colour by | yes | yes, but some choices colour few shows (J4) | yes, in a very long line |
| Compare with | yes | yes | too long (J5) |
| Boundaries | yes | flat only; in 3D nothing changes but a line under the map | yes, in technical words |
| Theme | no: mixes a look (Night) with findings (Density, Groups) | yes | yes |
| Show flat / Show in 3D | yes | yes | not needed |
| Years | yes | little at first: it opens on 2026, with everything still there and two tangled paths | yes |
| Myths | yes | yes, crowds the names | yes |
| Links | yes | faint from afar; almost invisible on the Engine layer | yes |
| Axes | yes | yes | yes; UMAP explains itself well |
| Filters | yes | yes | count below the screen |
| Motif, Stories by, Parallels | "Stories by" is unclear | Motif and Stories by: yes. Parallels: I could not see any lines with the first motif | very long |

## Combinations

- **J3. Groups with Compare: every group name twice.** The large names and the arrows' names lie on each other in the middle. *Confusing.* Drop the large names while comparing.
- **Boundaries with Groups or Density:** two sets of tinted areas on top of each other; neither can be read. *Confusing.* Allow one background at a time (see Layout).
- **Boundaries, "the filter against the rest":** without a filter it says "set a filter first", which is good. With one, half the map is tinted grey for shows that are not drawn. *Confusing.* Show the rest faintly by itself, and add the two colours to the legend.
- **Boundaries, "liked or not":** with too few likes it says "at least four shows in each of two classes". *Polish.* Say "Like 2 more shows to see this."
- **Compare before and after a year, with Years on:** two controls over time at once. *Confusing.* Make them exclude each other.
- **Compare with Years:** two Play buttons, above and below the map. *Confusing.* Same remedy.
- **Compare hides the axes** while the Axes box stays ticked. *Polish.* Disable the box and say why.
- **A tight filter with Groups:** BBC and horror leaves 12 shows, and two of them get a cloud that covers a third of the map after Reset view. *Confusing.* No cloud for fewer than about five shows.
- **Network BBC, coloured by network:** every dot is grey, since only Apple and HBO have colours. *Polish.* Name it "Apple and HBO", or add colours for the largest networks.
- **The filter that follows the colour** (for example Country) is a good idea, but it vanishes with its setting when the colour changes: 130 shows became 3,746 without a word. *Judgement.* Keep it as a removable chip.
- Worked as expected: Years with a filter and Links; changing colour while Years plays; UMAP with Axes and with Boundaries; a pinned show outside the filter.

## State and flow

- **S1. Reset view resets only the camera.** Colour, filters, Compare and the pin stay. *Judgement:* call it "Fit", and add "Clear all" for the rest. At present, returning to the start takes one action per option.
- **S2. Back leaves the app.** Options replace the address instead of adding a step, so Back went to the page before the app. *Judgement:* add a step for Layer, Compare and pinning a show.
- **S3. A reload or shared address keeps** options, filters, pins and the year. It loses the zoom, the turn of the map and the position of the Compare slider. Acceptable, though a shared Compare always opens at its start.
- **S4. Hidden leftovers.** Switching Myths off keeps its motif, lens and parallels in the address, and Years keeps its year. Useful when switching back on; confusing in a shared link. *Polish.*
- **S5. Found only by accident:** tapping an axis word or a group name, a double tap to turn around a show, and shift-drag to move in 3D. *Polish:* one dismissible line on first use.
- **S6. First open** shows everything, coloured for Apple and HBO: most dots are grey. *Judgement:* genre gives a newcomer more to read.
- Every state could be left again by its own control. Escape does not close a group's card.

## Layout

**J1. Proposed grouping.** Four things people do, in this order:

| Group | Holds | Where |
|---|---|---|
| **Read** | Placed by (Layer), Colour | always visible |
| **Filter** | shows, network, decade, genre, the one that follows the colour, keep others faintly | one button with a count |
| **Add** | years, links, myths with its three controls, axes | tucked away |
| **Look and Analyse** | picture, flat or 3D, light or night; what lies behind the dots; compare | tucked away |

- **Split Theme.** Night is a look. Density, Groups and Boundaries are all things drawn behind the dots, so make them one choice: nothing, crowding, groups, borders. That removes the unreadable mixtures by itself.
- **Show what is on.** Under the bar: "258 of 3,746 · BBC × · drama × · Groups × · Clear all". This solves F7, S1 and the vanishing filter together.
- **Put the legend on the map**, bottom left, with "all 8" to open the full list.
- **Exclusions, each with its reason beside it:**
  - Borders need the flat map: offer "Switch to flat" there.
  - Compare turns off Years, Myths, Borders and Axes.
  - The links slider appears only when it has an effect.
- **Defaults:** Whole, colour by genre, nothing behind, axes on, 3D. Switching Years on should start playing from about 1990, or open there, rather than on 2026.
- **Phone:** find and Fit on top, chips in one scrolling line, and a bar at the bottom: Placed by, Colour, Filters, More. Each opens a sheet over the lower 45% of the screen, so the map stays in place and visibly reacts. Now, View pushes the map down to 574 of 800 with Myths on ([picture](ui-review/07-phone-view-open.png)), and Compare puts six lines of text above the map ([picture](ui-review/08-phone-compare.png)).

Mock: [desktop](ui-review/10-mock-desktop.png), [phone](ui-review/11-mock-phone.png). It is a static sketch of the arrangement, not a visual design.

**J2. "I pick the engine layer and I don't understand the projection."** I had the same trouble. The map changes completely, no line says what an engine is, and the show I was looking at moves or disappears. Three small changes:
1. One line on the map: "Placed by engine: what drives each episode. Close together means a similar engine."
2. Glide the shows from the old places to the new ones, as Compare already does. They like the animations, and this one would explain something.
3. Keep the pinned show in the frame (F5).

**J4. Colours that cover few shows.** Eight feelings and lead feeling cover 24 shows, page before the premiere 69, stated children 97, mood of the pilot 163, nearest motif 168. The map looks almost empty of colour. Put the number in the menu, "grief (24 shows)", and list these last. In country, most of the 24 themselves appear grey.

## Words

| Now | Suggested |
|---|---|
| Layer | Placed by |
| Whole / Hook / Engine / Question | the whole story / the opening idea / what drives each episode / the main character's question |
| Picture: PCA / PCA of the 24 / UMAP | Arrange by: main differences / differences among the 24 / neighbourhoods |
| Theme: Density / Groups | Behind the dots: crowding / groups |
| Boundaries: between the colours | Borders between colours (the box cuts it to "between the colou") |
| cluster | group |
| the 24 | your 24 shows, or whatever the person calls them |
| Reset view | Fit |
| Keep the others faintly | Show the rest faintly |
| Stories by: region | Sort myths by: region |
| stated origin / stated children | based on / led to |
| page before the premiere | had a Wikipedia page before it aired |
| "Boundaries (SVM): 57% of shows held back fall on the right side, each class counted equally; guessing gives 50%." | "The border puts 57% of shows on the right side. Guessing: 50%." |
| "This picture holds 17% of the differences, so trust the lists more." | "The map is a rough sketch. The lists are exact." |
| "hook is turned to fit whole first, so an arrow is a change of neighbours, not a rotated picture. 1059 shows have no text for hook; groups that mostly lack one have no arrow." (**J5**) | "Arrows show which groups move." The rest behind an "i". |
| "areas: groups found in the full texts, sized by their shows; zoom in and they split; tap a name" | "Tap a group. Zoom in to split it." |
| "Status: sketch." and the question line | Remove on this view; on a phone they take two lines from the map. |

Legends run on one line that scrolls sideways without any sign of it. At 1280 wide, "nearest region of myth" needs 2,871 pixels and "nearest motif" 2,319, so most of the key is out of sight. *Confusing.* Let it wrap, and keep the source note behind the tag.

## Accessibility

- **Focus is lost after every change** (F8). The order itself is sensible: search, controls, filters, axes. Every input has a name.
- **The map cannot be moved or tapped by keyboard.** Search and the lists cover finding a show; group names have no other way in. *Judgement:* list the groups in the legend as buttons.
- **Changes are silent for screen readers.** Make the show count a live region.
- **Touch sizes:** menus are 34 high, tick boxes 21, axis words 24, the pin's × 26 x 29. Aim for 44. On the phone, "For you" now wraps to two lines, because Space joined the top bar.
- **Contrast on white:**
  - The small grey text is fine: 5.7 to 1.
  - The teal axis words are 3.7, below the 4.5 wanted for text of that size. A darker teal such as `#0f766e` would do.
  - Yellow, green and pink dots (2.1 to 2.5) and control borders (1.8) are below the 3 wanted for graphics.
- **Colour alone:** the axes have signs as well as colours, which is good. Classes of dots have only colour, with up to eight at once. Hovering a legend entry could light up its shows and fade the rest.

## Limits of this review

The container imitates a graphics card, so I did not judge speed; nothing stalled. Touch was emulated, not tried on a phone. Colour by was checked with every new option on the Plain theme, and with seven options under all Themes; the other seven feelings were taken to behave like warmth. Pinch zoom and a real screen reader were not tried.
