# Verification

## Sunday edition

The image contains 30 stories across 9 geographic regions, including 4 lead and secondary items and 26 entries in a two-column grid. The count includes two events on official Sunday schedules. The other entries have coverage dated Sunday in the publisher’s local time, including syndicated reports on Friday or Saturday events. [Per-story sources and fact copy](CONTENT.md)

The F-16 went down Friday. The Fujian fire and Chelsea win occurred Saturday. Lula’s procedure took place in São Paulo, so the map marks Brasília as a reference. The map uses 15 separate labelled pins, including reference locations from the brief. Its continent outlines are original simplified polygons. The timeline uses published UTC times, conversions from stated local timestamps and official schedules. The date check retains the calendar facts and describes the actual edition. [Map and timeline sources](CONTENT.md)

The 16 scene captions refer to included stories. The maps and scenes use editorial illustrations. The 300 px preview preserves the masthead, date, lead, larger pictograms and section headings. The story copy, tiny scoreboard, pin labels and timeline details are intended to be read at full size.

## Items omitted from the brief

The cited coverage below establishes an earlier reporting date or a related fact. Sunday coverage supporting these 14 items was not confirmed. The supplied wording remains in [CONTENT.md](CONTENT.md).

| Item | Finding |
| --- | --- |
| 10 · Japan household support | The Reuters report was published 4 December. [Reuters](https://www.investing.com/news/economy-news/japan-eyes-household-support-programme-of-up-to-188-billion-a-year-nikkei-says-5068524) |
| 14 · Iran war leverage | The located AP dispatch and ABC syndication were dated 5 December. [AP through ABC](https://abcnews.com/Business/wireStory/democrats-new-leverage-restrict-trumps-war-iran-government-138687546) |
| 18 · West Bank churches | Reports on the attacks were dated 1–2 December. A Sunday UN News item carrying the stated condemnation was unconfirmed. [AP reporting](https://apnews.com/article/7827eb0be8e4f2dad23f9fb394232076) |
| 19 · Ebola vaccine trial | AFP reported the first doses earlier in the week in DR Congo. No Sunday UN dispatch was verified. [AFP](https://www.afp.com/en/volunteers-get-ebola-candidate-vaccine-dr-congo-trial-begins) |
| 20 · Yemen water crisis | UNICEF’s release and UN Geneva’s briefing were dated 1 December. [UNICEF](https://www.unicef.org/press-releases/yemens-taiz-city-deepening-water-crisis-threatens-childrens-lives) |
| 21 · Carney climate plan | Canada unveiled the plan on Thursday, 3 December. [AP](https://apnews.com/article/7bc733c2c8a9c164b88ea564fd0f3038) |
| 23 · Harry security | The coverage describes a Home Office security decision and an earlier court loss. The claim of a new Sunday case ruling was unconfirmed. [Saturday reporting](https://parade.com/news/prince-harry-brought-his-family-home-but-the-u-k-wont-pay-to-guard-them) |
| 30 · Pentagon and Musk | A Sunday source for the proposed $1 billion cost was unconfirmed. |
| 31 · Kennedy Center | The underlying AP reporting was dated Friday, 4 December. [AP through the Philadelphia Inquirer](https://www.inquirer.com/news/nation-world/trump-kennedy-center-closure-judge-ruling-two-years-no-demolition-20261204.html) |
| 33 · U.S. flu | Coverage of the surge and holiday gatherings was dated Friday, 4 December. [ABC News](https://abcnews.com/alerts/FluSeason) |
| 35 · Kim’s return | The reports on Kim’s return from China were dated Friday, 4 December. [Yonhap](https://en.yna.co.kr/view/AEN20261204000453315) |
| 37 · Washington school sports | AP syndication was dated 4 December and described the Thursday ruling. [AP through OPB](https://www.opb.org/article/2026/12/03/washington-court-transgender-girls-sports/) |
| 38 · Ethiopia, Abyei and heat | A single matching Sunday UN News in Brief dispatch was unconfirmed. |
| 39 · Vatican abuse report | The Vatican commission’s findings were covered Thursday, 3 December. [CBS News](https://www.cbsnews.com/news/vatican-commission-abuse-victims-nuns-friars/) |

## Reproducibility and audits

- `git log --oneline -3` showed the license above the anchor commit `cf26305`. `.makefun/freshness.json` recorded drand round `34571884` and the brief’s wallet.
- Two consecutive `python3 draw.py` runs printed the identical result below. The PNG decoded in Pillow 10.2.0 as 1024 × 1024. The image is 62,546 bytes below the 150,000-byte target.
- The renderer audited 174 text boxes, with zero intersections and zero text boxes outside a panel or the canvas. The drawn copy audit checked all 30 headlines and bodies, 16 scene captions, 15 pin labels, 8 timeline event labels and the rendered date-check sentence. The map audit verified that all pin markers and label backgrounds are within the map band, that the markers and label backgrounds are each disjoint and that no label covers a marker.
- Inspected the full image at 1× and 3×, the 300 px thumbnail and enlarged crops of the masthead, scenes, map and timeline. The final set includes identifiable pictograms and clear map leaders. Tested 48, 64, 80, 96, 112 and 128 color palettes and selected 96 to retain antialiasing in the small copy.
- `MAKEFUN_OUTPUT_DIR=/tmp/outtest python3 main.py` and `cmp entry.png /tmp/outtest/entry.png` confirmed byte-identical output and silent execution. A separate check used `python3 -S` to verify that the entry point runs without site packages.
- The local adversarial harness ran 4,161 checks. It exercised all 44 brief items’ headline strings, 30 story bodies and 7 extra strings at 8 widths and 3 layout configurations. Of those cases, 885 fitted and 1,059 were rejected without changing pixels. It also checked 1,875 exact-width boundaries, 300 generated overlap scenarios, 6 invalid inputs, 2 intentionally failed audits, 18 malformed manuscripts and 16 output cases including a 12-process write test.
- A fresh `git clone --no-local` in `/tmp` reproduced the exact PNG bytes from the candidate files before commit. All 4,161 adversarial checks also passed there.
- The workspace’s `.git` directory is read-only. `git add -A` failed when it tried to create `.git/index.lock`. The verified candidate was prepared for commit in the writable clone from the same anchor.

```text
OK entry.png 87454 bytes SHA-256 1c2347f4cce88cf00f25a4f92656bad8856fb17c368206993a1cf3d5c41f1848 174 text boxes audited
```
