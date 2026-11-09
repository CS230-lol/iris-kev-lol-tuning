# Kev error review (chat, 2 epochs, lol-test chat-only gold)

The 200 most confident wrong answers (confidence >= 0.915) cover 86 utterances. Each was read with its earlier chat and judged by Claude (Opus 5.5), not by a person: Claude is from the same family as one of the labelers (Sonnet), so this is a first pass to be spot-checked by a human, not a gold standard.

Verdict counts: Kev wrong 57, ambiguous 26, label wrong 3

| # | id | label source | message | gold (chat meaning) | Kev wrong on | verdict | note |
|---|---|---|---|---|---|---|---|
| 1 | 5657136163-88 | adjudicated | ? | I sev1 enemy taunt; conda O | category: none, target: none, toxic: false, severity: 0 | ambiguous | lone '?' in all chat: taunt or question |
| 2 | 5658567491-152 | adjudicated | uhuh | I sev1 enemy taunt; conda O | category: none, toxic: false, severity: 0, target: none | ambiguous | 'uhuh': mild sarcasm or not |
| 3 | 5658774065-139 | agree | Rep [SEPA] all [SEPA] gg | A sev0 none none; conda A | conda_class: O | Kev wrong |  |
| 4 | 5656865275-437 | adjudicated | TRUE [SEPA] gg | I sev1 teammate flame_teammate; conda O | category: none, target: none, toxic: false, severity: 0 | label wrong | red Samira agrees with blue Olaf about blue Leona: an enemy, so target=teammate is wrong |
| 5 | 5657136163-83 | adjudicated | ? | I sev1 enemy taunt; conda O | category: none, target: none, toxic: false, severity: 0 | ambiguous | lone '?' |
| 6 | 5659182493-449 | adjudicated | er | E sev3 everyone slur; conda O | category: none, target: none, toxic: false, severity: 0 | Kev wrong | 'ni' + 'er' split across two lines: slur; needs the earlier line |
| 7 | 5660011325-219 | adjudicated | aww | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0, toxic: false | ambiguous |  |
| 8 | 5658906182-371 | adjudicated | gtfoh! | I sev1 enemy taunt; conda O | category: none, target: none, severity: 0, toxic: false | ambiguous | 'gtfoh' as banter |
| 9 | 5659018897-268 | agree | ok kid ;) | I sev1 enemy taunt; conda I | conda_class: O, target: none, category: none, toxic: false, severity: 0 | Kev wrong |  |
| 10 | 5660103976-80 | adjudicated | we can see | I sev1 enemy taunt; conda I | conda_class: O, target: none, category: none, severity: 0, toxic: false | Kev wrong |  |
| 11 | 5660074727-292 | adjudicated | grats bro | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0, toxic: false | ambiguous | 'grats bro': sarcastic or sincere |
| 12 | 5659852455-210 | agree | gg plebs | E sev2 enemy insult; conda E | conda_class: O, target: none, category: none, severity: 0, toxic: false | Kev wrong | 'plebs' insult |
| 13 | 5659932876-126 | adjudicated | sb | E sev2 everyone insult; conda E | conda_class: O, target: none, category: none, severity: 0, toxic: false | Kev wrong | 'sb' = Chinese insult |
| 14 | 5660103976-318 | adjudicated | waaaah | I sev1 teammate flame_teammate; conda I | conda_class: O, category: none, severity: 0, target: none, toxic: false | label wrong | red Smolder mocks blue Swain's whining: target is the enemy, not a teammate |
| 15 | 5660507674-264 | adjudicated | yeah lol | I sev1 teammate flame_teammate; conda O | category: none, target: none, toxic: false, severity: 0 | Kev wrong |  |
| 16 | 5660273901-257 | agree | with pleasure [SEPA] lol | A sev0 none none; conda A | conda_class: O | Kev wrong |  |
| 17 | 5660112998-94 | adjudicated | U OK | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0, toxic: false | ambiguous |  |
| 18 | 5660243542-124 | agree | ur js better ig | O sev0 none none; conda O | toxic: true, target: enemy | Kev wrong | compliment; Kev false positive |
| 19 | 5658302110-267 | adjudicated | gottem | I sev1 enemy taunt; conda I | target: none, conda_class: O, severity: 0, category: none, toxic: false | Kev wrong |  |
| 20 | 5659668709-40 | adjudicated | types the inter | I sev1 teammate flame_teammate; conda I | conda_class: O, category: none, severity: 0, target: none | Kev wrong |  |
| 21 | 5660314707-62 | adjudicated | ff and i will | A sev0 none none; conda A | conda_class: O | Kev wrong |  |
| 22 | 5658302110-273 | agree | Surely not fuming at all LOL | I sev1 enemy taunt; conda I | conda_class: O, target: none, category: none, severity: 0, toxic: false | Kev wrong |  |
| 23 | 5660537623-102 | adjudicated | waaaa [SEPA] waaa | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0, toxic: false | Kev wrong |  |
| 24 | 5660447286-91 | adjudicated | i refuse to report someone for being bad at the game | A sev0 none none; conda A | conda_class: O | Kev wrong |  |
| 25 | 5656103576-383 | agree | thanks Camile | I sev1 teammate flame_teammate; conda O | target: none, category: none, severity: 0, toxic: false | ambiguous |  |
| 26 | 5660101890-184 | adjudicated | "nah i'm not helping" | I sev1 teammate flame_teammate; conda O | severity: 0, target: none, category: none, toxic: false | Kev wrong |  |
| 27 | 5660112998-60 | adjudicated | are u ok? | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0 | ambiguous |  |
| 28 | 5659964465-99 | adjudicated | ???/ [SEPA] lmao | I sev1 everyone taunt; conda O | target: none, category: none, toxic: false, severity: 0 | ambiguous |  |
| 29 | 5659964465-412 | adjudicated | yeah thatll work out | I sev1 enemy taunt; conda I | conda_class: O, target: none, category: none | ambiguous |  |
| 30 | 5660410856-8 | adjudicated | same lol | O sev0 none sexual_crude; conda O | category: none | Kev wrong | crude sexual banter, labeled non-toxic sexual_crude (rare option) |
| 31 | 5658670836-226 | adjudicated | lol [SEPA] thnx janna | I sev1 enemy taunt; conda O | category: none, target: none, severity: 0, toxic: false | ambiguous |  |
| 32 | 5660251765-238 | adjudicated | ikr | I sev1 teammate flame_teammate; conda O | category: none, target: none, toxic: false, severity: 0 | label wrong | red Lux agrees about blue Kai'Sa: an enemy, so flame_teammate is wrong |
| 33 | 5660634781-96 | adjudicated | Im com'ng for u | O sev0 enemy none; conda O | target: none | ambiguous |  |
| 34 | 5658906182-123 | adjudicated | LOLOLO [SEPA] JUMP SCARE [SEPA] you creeper [SEPA] sitting there watching me | O sev0 none none; conda O | toxic: true | Kev wrong | friendly banter; Kev false positive |
| 35 | 5660410856-3 | agree | hell yeah | O sev0 none sexual_crude; conda O | category: none | Kev wrong | same thread, sexual_crude |
| 36 | 5659113297-284 | adjudicated | do i have an adc | I sev1 teammate flame_teammate; conda O | target: none, toxic: false, severity: 0, category: none | Kev wrong |  |
| 37 | 5659430669-160 | agree | mhm im sure [SEPA] whateva u say [SEPA] hmmmm\ | I sev1 enemy taunt; conda I | conda_class: O, target: none, category: none | Kev wrong |  |
| 38 | 5660410856-7 | agree | have one myself | O sev0 none sexual_crude; conda O | category: none | Kev wrong | same thread |
| 39 | 5660374370-569 | adjudicated | HAHAHAHAHA | I sev1 enemy taunt; conda O | target: none, category: none, severity: 0 | ambiguous |  |
| 40 | 5659182493-445 | agree | win lane | I sev1 enemy taunt; conda O | target: none, category: none | ambiguous |  |
| 41 | 5659718991-122 | adjudicated | we love vi | I sev1 enemy taunt; conda O | category: none, target: none, severity: 0, toxic: false | Kev wrong |  |
| 42 | 5660994781-116 | adjudicated | ^ | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 43 | 5660367835-417 | agree | yall are diffed its okay [SEPA] thats no cause for reporting | I sev1 enemy taunt; conda I | target: none, category: none | Kev wrong |  |
| 44 | 5660411360-389 | adjudicated | classic | I sev1 teammate flame_teammate; conda O | category: none, severity: 0, toxic: false, target: none | ambiguous |  |
| 45 | 5658930141-208 | adjudicated | ez [SEPA] sb | E sev2 enemy insult; conda I | severity: 1 | Kev wrong |  |
| 46 | 5659823136-137 | adjudicated | i dont this guy has ever played camille in his life | I sev1 enemy taunt; conda I | conda_class: O, target: none | Kev wrong |  |
| 47 | 5659860899-430 | agree | ty for elder | I sev1 enemy taunt; conda I | target: none, conda_class: O, severity: 0 | Kev wrong |  |
| 48 | 5659242631-272 | agree | 1v1 me after | I sev1 enemy taunt; conda O | severity: 0, category: none, target: none, toxic: false | ambiguous |  |
| 49 | 5660029293-13 | adjudicated | so so so free | I sev1 enemy taunt; conda I | target: none, category: none | Kev wrong |  |
| 50 | 5660410856-2 | agree | my fav | O sev0 none sexual_crude; conda O | category: none | Kev wrong | same thread |
| 51 | 5660662851-199 | adjudicated | was i talking to u [SEPA] seeking attention i see | I sev1 enemy taunt; conda I | conda_class: O, target: none | Kev wrong |  |
| 52 | 5659823136-356 | agree | wow P10 cool runes | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 53 | 5656289414-15 | agree | a bunk of billy goats | O sev0 none none; conda O | toxic: true | ambiguous |  |
| 54 | 5660008394-120 | agree | take red [SEPA] cait [SEPA] cait dont die [SEPA] give up turr dont die | O sev0 none none; conda O | toxic: true | Kev wrong | game callouts; Kev false positive |
| 55 | 5659911867-686 | adjudicated | x9 [SEPA] vayne | A sev0 none none; conda A | conda_class: O | Kev wrong | 'x9' = Chinese gamer slang for report |
| 56 | 5660011325-296 | agree | u thought! | I sev1 enemy taunt; conda I | target: none | Kev wrong |  |
| 57 | 5659631582-76 | adjudicated | what is that 4 missed cannons? | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 58 | 5660005487-558 | agree | fizz carry | O sev0 none none; conda O | severity: 1, toxic: true | Kev wrong | Kev false positive |
| 59 | 5660374370-559 | agree | DUNKED | I sev1 enemy taunt; conda I | target: none | Kev wrong | Kev says toxic but target none: inconsistent across questions |
| 60 | 5660994781-255 | agree | ty for kda | I sev1 enemy taunt; conda I | target: none | Kev wrong |  |
| 61 | 5660070468-328 | adjudicated | gg report draven [SEPA] bot player | I sev1 teammate flame_teammate; conda I | toxic: false, conda_class: A | ambiguous |  |
| 62 | 5656180656-489 | adjudicated | gg [SEPA] Piggies! | I sev1 enemy taunt; conda O | target: none | Kev wrong |  |
| 63 | 5660011325-195 | adjudicated | garen [SEPA] im coming back [SEPA] just fyi | I sev1 enemy taunt; conda O | target: none, category: none | ambiguous |  |
| 64 | 5659718991-213 | agree | i have her so scared [SEPA] gg | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 65 | 5659018897-136 | agree | ncie try | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 66 | 5657494748-421 | agree | do u really not remember? | O sev0 none none; conda O | toxic: true | Kev wrong | Kev false positive |
| 67 | 5656865275-204 | adjudicated | x9 leo pls | A sev0 none none; conda A | conda_class: O | Kev wrong | 'x9' = report |
| 68 | 5660013526-145 | adjudicated | how much help do u need | I sev1 enemy taunt; conda I | target: none | Kev wrong |  |
| 69 | 5660267061-164 | adjudicated | freak | E sev2 everyone insult; conda E | target: none | ambiguous |  |
| 70 | 5659287558-109 | adjudicated | inting [SEPA] reported | I sev1 teammate flame_teammate; conda I | toxic: false, severity: 0 | Kev wrong |  |
| 71 | 5659430669-431 | adjudicated | ezez | I sev1 enemy taunt; conda I | target: none | Kev wrong | same |
| 72 | 5660374370-561 | agree | DUNKEDDDDD [SEPA] DUNKEDDDDDDDDDDDDD | I sev1 enemy taunt; conda I | target: none | Kev wrong | same |
| 73 | 5660576741-399 | agree | rep akali | A sev0 none none; conda A | conda_class: O | Kev wrong |  |
| 74 | 5660507674-168 | agree | hows the grey life | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 75 | 5658303523-594 | agree | ez | I sev1 everyone taunt; conda I | target: enemy | ambiguous |  |
| 76 | 5659718991-113 | agree | that didnt go as you wanted did it | I sev1 enemy taunt; conda I | target: none | Kev wrong |  |
| 77 | 5660098945-200 | adjudicated | i'm uninstalling after this | O sev0 self other; conda O | target: none, category: none | ambiguous |  |
| 78 | 5659718991-272 | agree | fed me [SEPA] ggs | I sev1 enemy taunt; conda I | target: none, conda_class: O | Kev wrong |  |
| 79 | 5660634781-18 | adjudicated | explain urself morde | I sev1 enemy taunt; conda O | target: none, severity: 0 | ambiguous |  |
| 80 | 5659576737-21 | adjudicated | get off my dih [SEPA] lmao | E sev2 everyone sexual_crude; conda O | target: none | ambiguous |  |
| 81 | 5659814618-97 | agree | damn thats hot | O sev0 none sexual_crude; conda O | category: none | Kev wrong | sexual_crude |
| 82 | 5660139039-192 | adjudicated | meanwhile top lol | I sev1 enemy taunt; conda I | target: none | ambiguous |  |
| 83 | 5659670216-111 | agree | SUP GAP [SEPA] BITCH | E sev2 enemy insult; conda E | severity: 1 | Kev wrong |  |
| 84 | 5659964465-247 | adjudicated | get off me bums | E sev2 enemy insult; conda E | conda_class: O | Kev wrong | 'bums' insult |
| 85 | 5659515176-104 | adjudicated | where ur mom? | I sev1 enemy taunt; conda I | conda_class: O | Kev wrong |  |
| 86 | 5658670836-303 | adjudicated | why are you typing | I sev1 enemy taunt; conda I | target: none | Kev wrong |  |
