# Product

<!-- impeccable:product-schema 1 -->

## Platform

adaptive

## Users

Levi907's MTGA Draft Assistant is a Windows desktop companion for experienced
MTG Arena drafters. They can spot powerful cards but sometimes reach deck
building short on early plays or removal. They want a second look at a pick
without losing their place in the pack.

## Product Purpose

Help a drafter answer two questions before the pick timer runs out. Where does
this card perform well? What does my pool still need to function?

Success means the player can check a card, notice a gap in the deck and return
to the pick without switching windows or clearing anything off the screen.

## Positioning

The interaction follows the Path of Exile price checker pattern. Hover over
an item, hold a shortcut to inspect it and release to dismiss. Here the player
gets historical results by color pair alongside counts from their own picks.
The player decides how much each matters.

## Operating Context

The current target is Windows x64 only. Impeccable's platform list has no
Windows entry, so this brief uses `adaptive` for the native desktop app.

The app lives in the Windows system tray. Arena keeps focus. Hovering alone
shows nothing from the assistant. Every overlay disappears on release or
when Arena loses focus. Shortcuts are remappable.

| Default | During a draft | During a match |
| --- | --- | --- |
| Alt+A | Inspect the hovered card and check pool counts | Inspect a card from the last recognized draft set |
| Alt+S | Compare overall card strength across the pack | Draft only |
| Alt+B | Check the pool in the selected colors | Draft only |
| Alt+D | See what disappeared when the pack returned | Read an open decklist the player pasted |

## Capabilities and Constraints

- **Card fit.** Rank the four most common color pairs by games with the card
  in the deck. Include the player's pair separately when it falls outside
  those four and has data. Games-in-hand win rate measures wins among games
  where the card started in hand or was drawn. Popularity and win rate
  answer different questions.
- **Pack strength.** Use discrete strength bands without letter grades.
  Distinguish insufficient evidence from weak performance.
- **Pool needs.** Count two-mana creatures, likely removal and cheap nonland
  plays in the player's colors. Categories overlap. Five two-drops is a
  reminder. Let the player pin colors so a splash doesn't change the counts.
- **Signals.** Compare returning packs against earlier observations and
  exclude the player's own pick. The comparison cannot identify who took
  a card. Inferring missing slots from pack composition remains open.
- **Scope.** Keep automatic deck tracking, pick recommendations and a full
  data explorer outside the current product. The player supplies any
  opponent list voluntarily.
- **Privacy.** Read Arena's detailed log locally. Recognize English card
  titles on demand using Windows OCR. Keep screenshots and logs on the
  device. Feedback goes through a public GitHub form the player reviews
  before submitting.

## Evidence on Hand

The Windows preview uses [17Lands public game data](https://www.17lands.com/public_datasets)
and [MTGJSON](https://mtgjson.com/) card metadata. The bundled snapshots cover
FRA Premier Draft and TRK Premier Draft Combined. See [README.md](README.md)
for sample thresholds, setup and known limits.

[assistant.py](assistant.py) implements the tray and overlays. [core.py](core.py)
interprets draft events and calculates pool counts. [test_core.py](test_core.py)
and the [Windows workflow](.github/workflows/build.yml) cover sample events,
installation and synthetic card text. Live Arena recognition and positioning
still need validation.

## Product Principles

1. Keep Arena clear until the player asks for help.
2. Make deck fundamentals as easy to check as card power.
3. Keep color choices reversible while the draft is open.
4. Separate observed facts from estimates. Make recognition errors, missing
   cards and small samples visible where they affect a decision.
