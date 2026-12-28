# Levi907's MTGA Draft Assistant

Hold a shortcut while MTG Arena is active. Release to hide everything.

Offline statistics calculated from [17Lands public game data](https://www.17lands.com/public_datasets) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). FRA Premier Draft (2026-10-17) and TRK Premier Draft Combined (2026-12-08). Card metadata from [MTGJSON](https://mtgjson.com/). Unofficial fan content. Wizards of the Coast owns Magic and its trademarks. No endorsement implied.

## Get started

Download **Levi907-Setup.exe** from [Releases](https://github.com/NMaass/levi907-mtga-draft-assistant/releases). This is an unsigned Windows x64 preview. Use English Arena in windowed or borderless mode, with the Windows English OCR language feature installed. In Arena, enable **Options → Account → Detailed Logs (Plugin Support)** and restart Arena before drafting. Launch the assistant from Start. A **7** appears in the notification area. Right-click it to pin a color pair, change the four shortcuts and their modifier, [give public feedback](https://github.com/NMaass/levi907-mtga-draft-assistant/issues/new?template=feedback.yml), or quit.

**Upgrading** Quit the old tray app before installing. Saved custom shortcuts are preserved. To restore the original bindings, right-click **7 → Colors and shortcuts → Restore Alt+A / S / B / D → Save**.

While Arena is active, the assistant registers the four Alt combinations with Windows. It releases them on focus loss. If another app already reserved a combination, the tray tooltip lists the conflict and the assistant falls back to checking held keys. Other modifiers and standalone keys remain available.

| Hold | While drafting |
|---|---|
| Alt + A | Hover until the title enlarges, then inspect the recognized card. Check its name. |
| Alt + S | Show a colored dot beside each recognized pack title. |
| Alt + B | Count on-color two-mana creatures, likely removal and cheap plays. |
| Alt + D | See what disappeared when the pack came back, excluding your pick. |

In matches Alt + A uses the last recognized draft set. For open-decklist matches, right-click the tray icon and select **Paste open decklist**. Hold Alt + D during play to read it, using the up and down arrows to scroll. The pasted list stays in memory until replaced, cleared or the app exits. It never reads the opponent’s hidden cards. There is no automatic deck tracker. The assistant reads the local Player.log and uses Windows text recognition on the monitor under the pointer only when inspecting a card or pack. Images stay in memory on this PC. No log or screenshot uploads. Feedback opens a public GitHub form for you to review and submit.

## Reading the numbers

The first four pairs are ranked by games with the card in the deck, including splashes. Your pair appears in mint and gets an extra row when outside the top four. GIH win rate counts games won among games where the card was in the opening hand or drawn. A dash means fewer than 100 such games. These are historical associations and do not measure a card's impact on your deck.

Dots rank overall GIH win rate within the set in six equal-frequency bands from red through orange and yellow to green. Gray means fewer than 200 games in hand. No letter grades.

Auto uses the two most frequent colors in your picks. Pin colors in the tray to ignore a splash. The two-drop goal of five is a reminder. Cheap plays include nonlands costing one or two and can overlap with the other counts. Removal uses rules-text patterns and can miss conditional effects or count a trick. Missing bonus cards are excluded. Wheel comparisons assume eight seats, one pick per player and a complete log. No seat attribution or pack collation guesses.

## Preview limitations

Only the two listed datasets ship in this build. Other events in these sets use the same Premier baselines. The app needs human draft events in the current log. Relaunching Arena can clear that history. Title recognition can miss cards or select a neighbor, particularly with alternate art, small text, overlapping previews and multiple monitors. Windows smoke tests use synthetic text. Live Arena validation is pending.

## Development

See the [Windows workflow](.github/workflows/build.yml) for Python 3.11 dependencies, tests, PyInstaller and Inno Setup steps. Run `python -m unittest` anywhere. To rebuild a dataset, install NumPy and run `python compile_data.py FRA game_data_public.FRA.PremierDraft.csv.gz inputs/FRA.json` from a work directory with the input MTGJSON file stored under a separate path (for example `inputs/FRA.json` instead of `FRA.json`). The output file is named after the set. Additional MTGJSON set files can follow the first one.
