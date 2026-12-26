# Daily Book Idea Explainer — Complete Specification & Schedule

## 1. Workflow Overview
- **Workflow Name:** Daily Book Idea Explainer
- **Purpose:** Extract true random, high-density, granular book ideas exclusively from the curated `book_lists` below, explaining exact causal mechanisms, constraints, trade-offs, failure modes, and edge cases rather than generic summaries.

## 2. Scheduling Cadence
- **Frequency:** Every 4 days
- **Interval:** 4 days
- **Time:** 09:26 AM (`09:26:00`)
- **Timezone:** `Asia/Ho_Chi_Minh` (UTC+7)
- **Ideas per Scheduled Run:** 4
- **Previous Anchor Run:** `2026-12-23` at `09:26` (`Asia/Ho_Chi_Minh`)
- **Next Scheduled Run:** `2026-12-27` at `09:26` (`Asia/Ho_Chi_Minh`)
- **RRULE (iCalendar / VEVENT):**
```text
BEGIN:VEVENT
RRULE:FREQ=DAILY;INTERVAL=4;BYHOUR=9;BYMINUTE=26;BYSECOND=0
DTSTART;TZID=Asia/Ho_Chi_Minh:20261223T092600
END:VEVENT
```
- **Catch-Up Logic (External to RRULE):** Any one-off catch-up counts (e.g., remaining ideas owed from a missed run) and cross-run repeat tracking are handled outside the `RRULE`.

## 3. Selection & Randomness Rules
- **Source Constraint:** Pick **exclusively** from the books listed in Section 6 (`book_lists`). Never invent or substitute titles outside this manifest.
- **Randomness:** Use true blind randomness across curators and titles without forcing equal curator quotas.
- **Granularity / Focus:** Select **one specific, granular idea** explored in depth—never a full-book summary or generic overview.
- **Repetition Rule:** Do not over-police repeats; prioritize true randomness across books, chapters/subsections, and specific mechanisms.

## 4. Output Contract & Strict Formatting Rules
- **Entry Separator:** Separate each idea entry with `---`
- **Mandatory Header Fields (in exact order):**
  1. `Book & Author`
  2. `Recommended By`
  3. `Chapter / Section` — **Must explicitly name the specific subsection, case study, or mechanism; never just a chapter number or title.**
  4. `Category` — **Must strictly match one of the 6 strings in Section 5.**
  5. `Core Idea of the Book`
  6. `Idea Covered`
- **Body Structure:**
  - Immediately after the metadata headers, write a **single cohesive, dense, multi-sentence paragraph** (longer than a brief summary, self-contained for another AI or reader).
  - Prioritize the **exact causal mechanism, constraints, trade-offs, failure modes, edge cases, and real-world consequences**.
- **Strict Bans:**
  - NO bullet points
  - NO numbered lists
  - NO three-point framing
  - NO intro or outro filler
  - NO recap clichés
  - NO judgmental or moralizing language
  - NO tables unless comparing raw numbers

## 5. Allowed Categories
1. `Biology, Evolution & Genetics`
2. `Business, Finance & Decision-Making`
3. `Physics, Engineering & AI Systems`
4. `History, Geopolitics & Public Policy`
5. `Biography, Memoir & Personal Character`
6. `Fiction, Drama & Escapism`

## 6. Complete `book_lists` Manifest

### User (5 titles)
- Four Thousand Weeks — Oliver Burkeman
- The Mating Mind — Geoffrey Miller
- The 5 Love Languages — Gary Chapman
- Wizard: The Life and Times of Nikola Tesla — Marc J. Seifer
- Tesla: Inventor of the Electrical Age — W. Bernard Carlson

### Charlie Munger (43 titles)
- Influence — Robert B. Cialdini, PhD
- Outliers — Malcolm Gladwell
- The Selfish Gene — Richard Dawkins
- Guns, Germs, and Steel — Jared Diamond
- Seeking Wisdom — Peter Bevelin
- The Outsiders — William N. Thorndike
- Titan — Ron Chernow
- Only the Paranoid Survive — Andrew S. Grove
- Einstein — Walter Isaacson
- Benjamin Franklin — Walter Isaacson
- Getting to Yes — Roger Fisher
- The Autobiography of Benjamin Franklin — Benjamin Franklin
- The Blind Watchmaker — Richard Dawkins
- The Little Book of Common Sense Investing — John C. Bogle
- Hard Drive — James Wallace
- Genome — Matt Ridley
- In The Plex — Steven Levy
- A Universe from Nothing — Lawrence M. Krauss
- Faraday, Maxwell, and the Electromagnetic Field — Nancy Forbes
- Judgment in Managerial Decision Making — Max H. Bazerman
- Living within Limits — Garrett Hardin
- The Language Instinct — Steven Pinker
- The Wealth and Poverty of Nations — David S. Landes
- Yes! — Noah J. Goldstein, Robert B. Cialdini & Steve J. Martin
- A Matter of Degrees — Gino Segre
- Deep Simplicity — John Gribbin
- Fiasco — Frank Partnoy
- How the Scots Invented the Modern World — Arthur Herman
- Ice Age — John Gribbin
- Models of My Life — Herbert A. Simon
- The Warren Buffett Portfolio — Robert G. Hagstrom
- Three Scientists and Their Gods — Robert Wright
- A Piece of the Action — Joe Nocera
- Pride in Performance — Les Schwab
- Andrew Carnegie — Joseph Frazier Wall
- Benjamin Franklin — Carl Van Doren
- Getting It Done — Roger Fisher
- Master of the Game — Connie Bruck
- The Greatest Trade Ever — Gregory Zuckerman
- The Martians of Science — Istvan Hargittai
- The Third Chimpanzee — Jared Diamond
- Damn Right! — Janet Lowe
- The Richest Man in Babylon — George S. Clason

### Elon Musk (82 titles)
- Zero to One — Peter Thiel
- Atlas Shrugged — Ayn Rand
- Dune — Frank Herbert
- Steve Jobs — Walter Isaacson
- The Selfish Gene — Richard Dawkins
- The Art of War — Sun Tzu
- The Hitchhiker's Guide to the Galaxy — Douglas Adams
- Einstein — Walter Isaacson
- Foundation — Isaac Asimov
- Life 3.0 — Max Tegmark
- Benjamin Franklin — Walter Isaacson
- The Wealth Of Nations — Adam Smith
- What We Owe the Future — William MacAskill
- Masters of Doom — David Kushner
- Superintelligence — Nick Bostrom
- The Autobiography of Benjamin Franklin — Benjamin Franklin
- The Moon Is a Harsh Mistress — Robert A. Heinlein
- Deep Learning — Ian Goodfellow
- The Big Picture — Sean Carroll
- Consider Phlebas — Iain M. Banks
- Lying — Sam Harris
- Stranger in a Strange Land — Robert A. Heinlein
- Human Compatible — Stuart Russell
- On War — Carl von Clausewitz
- The Lord of the Rings — J. R. R. Tolkien
- The Player of Games — Iain M. Banks
- American Caesar — William Manchester
- Daemon — Daniel Suarez
- If the Universe Is Teeming with Aliens ... Where is Everybody? — Stephen Webb
- Surface Detail — Iain M. Banks
- The History of the Decline and Fall of the Roman Empire — Edward Gibbon
- Capital — Karl Marx
- Catherine the Great — Robert K. Massie
- Dune Messiah — Frank Herbert
- Excession — Iain M. Banks
- Look to Windward — Iain M. Banks
- Merchants of Doubt — Naomi Oreskes
- Our Final Invention — James Barrat
- Storm of Steel — Ernst Jünger
- The Fault in Our Stars — John Green
- The Hydrogen Sonata — Iain M. Banks
- The Wages of Destruction — Adam Tooze
- Twelve Against the Gods — William Bolitho
- Use of Weapons — Iain M. Banks
- A Clash of Kings — George R. R. Martin
- A Dance with Dragons — George R. R. Martin
- God Emperor of Dune — Frank Herbert
- Howard Hughes — Donald L. Barlett
- Ignition! — John Drury Clark
- Inversions — Iain M. Banks
- Matter — Iain M. Banks
- Screw Business As Usual — Richard Branson
- Second Foundation — Isaac Asimov
- Stalin — Simon Sebag Montefiore
- Structures — J. E. Gordon
- The Fifteen Decisive Battles of the World — Edward Shepherd Creasy
- The Machine Stops — E. M. Forster
- Waiting for Godot — Samuel Beckett
- A Feast for Crows — George R. R. Martin
- A Game of Thrones — George R. R. Martin
- A Storm of Swords — George R. R. Martin
- Chapterhouse — Frank Herbert
- Children of Dune — Frank Herbert
- Heretics of Dune — Frank Herbert
- Lord of the Flies — William Golding
- The Founders — Jimmy Soni
- Das Kapital — Karl Marx
- State of the Art — Iain M. Banks
- The Age of Napoleon — Will & Ariel Durant
- Forward the Foundation — Isaac Asimov
- Foundation and Empire — Isaac Asimov
- Liftoff — Eric Berger
- Modern Engineering for Design of Liquid Propellant Rocket Engines — Dieter K. Huzel
- Prelude to Foundation — Isaac Asimov
- The Life of Greece — Will & Ariel Durant
- Acts of Love — Talulah Riley
- Britannica Concise Encyclopedia — Britannica Editors
- Foundation and Earth — Isaac Asimov
- Foundation's Edge — Isaac Asimov
- Not Much of an Engineer — Sir Stanley Hooker
- Starhammer — Christopher B. Rowley
- The Stainless Steel Rat — Harry Harrison

### Warren Buffett (64 titles)
- Shoe Dog — Phil Knight
- How to Win Friends and Influence People — Dale Carnegie
- Influence — Robert B. Cialdini, PhD
- Poor Charlie's Almanack — Charlie Munger
- The Intelligent Investor — Benjamin Graham
- Seeking Wisdom — Peter Bevelin
- The Outsiders — William N. Thorndike
- A Short History of Nearly Everything — Bill Bryson
- Tools and Weapons — Brad Smith
- Common Sense on Mutual Funds — John C. Bogle
- Security Analysis — Benjamin Graham
- Stress Test — Timothy F. Geithner
- Personal History — Katharine Graham
- The Little Book of Common Sense Investing — John C. Bogle
- The Most Important Thing Illuminated — Howard Marks
- Charlie Munger — Tren Griffin
- The Clash of the Cultures — John C. Bogle
- The Most Important Thing — Howard Marks
- Bull — Maggie Mahar
- Tap Dancing to Work — Carol J. Loomis
- The Man Behind the Microchip — Leslie Berlin
- Common Stocks and Uncommon Profits and Other Writings — Philip A. Fisher
- Life Is What You Make It — Peter Buffett
- The General Theory of Employment, Interest, and Money — John Maynard Keynes
- The Great Crash 1929 — John Kenneth Galbraith
- A Few Lessons for Investors and Managers From Warren Buffett — Peter Bevelin
- Essays in Persuasion — John Maynard Keynes
- First A Dream — Jim Clayton
- Nuclear Terrorism — Graham Allison
- Paths to Wealth Through Common Stocks — Philip A. Fisher
- The Making of the President 1960 — Theodore H. White
- The Science of Hitting — Ted Williams
- Take on the Street — Arthur Levitt
- Where Are the Customers' Yachts or A Good Hard Look at Wall Street — Fred Schwed
- The Moment of Lift — Melinda Gates
- Business Adventures — John Brooks
- Common Stocks and Uncommon Profits — Philip A. Fisher
- Keeping At It — Paul A. Volcker
- Showing Up for Life — Bill Gates Sr.
- Supermoney — Adam Smith
- The Essays of Warren Buffett — Warren Buffett & Lawrence A. Cunningham
- The Ten Commandments for Business Failure — Donald R. Keough
- 40 Chances — Howard G. Buffett
- A Piece of the Action — Joe Nocera
- Dream Big — Cristiane Correa
- Investing Between the Lines — L.J. Rittenhouse
- Jack — Jack Welch
- Pride in Performance — Les Schwab
- The Farmer from Merna — Karl Schriftgiesser
- The Smartest Guys in the Room — Bethany McLean & Peter Elkind
- Warren Buffett's Ground Rules — Jeremy C. Miller
- Where Are the Customers' Yachts? — Fred Schwed
- Firefighting — Ben S. Bernanke et al.
- In an Uncertain World — Robert E. Rubin & Jacob Weisberg
- Limping on Water — Philip Beuth
- MiTek — Jim Healey
- One Thousand Ways to Make $1000 — F.C. Minaker
- Secrets of Successful Sales — Alison Edgar
- The Making of The President — Theodore White
- The One Week Budget — Tiffany Aliche
- The Theory of Investment Value — John Burr Williams
- The Ultimate Quotable Einstein — Albert Einstein
- The Warren Buffett CEO — Robert P. Miles
- The Wealth Choice — Dennis Kimbro

### Donald Trump (29 titles)
- All Quiet on the Western Front — Erich Maria Remarque
- Talent is Overrated — Geoff Colvin
- Unfreedom of the Press — Mark R. Levin
- Exonerated — Dan Bongino
- The Case Against Socialism — Rand Paul
- Ball of Collusion — Andrew C. McCarthy
- Defender in Chief — John Yoo
- How Trump is Making Black America Great Again — Horace Cooper
- Our Lost Declaration — Mike Lee
- Paloma Wants to be Lady Freedom — Rachel Campos-Duffy
- Restoring Our Republic — Ned Ryun
- Still Winning — Charles Hurt
- Taken for Granted — Gianno Caldwell
- The Amateur — Edward Klein
- The Capitalist Comeback — Andrew Puzder
- The Case for Nationalism — Rich Lowry
- The Harder You Work, the Luckier You Get — Joe Ricketts
- The Long Game — Mitch McConnell
- The Real Deal — George A. Sorial
- The Russia Hoax — Gregg Jarrett
- Triggered — Donald Trump Jr.
- The Da Vinci Code — Dan Brown
- The Great Revolt — Salena Zito
- The Watchman's Rattle — Rebecca Costa
- Justice on Trial — Mollie Ziegler Hemingway
- Rebuilding Sergeant Peck — John Peck
- Sacred Duty — Tom Cotton
- The Briefing — Sean Spicer
- With All Due Respect — Nikki R. Haley

### Steve Jobs (31 titles)
- Atlas Shrugged — Ayn Rand
- The Innovator's Dilemma — Clayton M. Christensen (1997)
- Only the Paranoid Survive — Andrew S. Grove (1988)
- Moby Dick — Herman Melville
- Autobiography of a Yogi — Paramhansa Yogananda (1946) (also listed separately as Paramahansa Yogada)
- The Structure of Scientific Revolutions — Thomas S. Kuhn (1962)
- Zen Mind, Beginner's Mind — Shunryu Suzuki (1970)
- On the Road — Jack Kerouac
- Be Here Now — Ram Dass (1971)
- High Fidelity — Nick Hornby (1995)
- The Dhammapada — Eknath Easwaran
- Meditation in Action — Chogyam Trungpa
- The Dharma Bums — Jack Kerouac
- The Way of Zen — Alan Watts (1957)
- Cutting Through Spiritual Materialism — Chogyam Trungpa (1973)
- Das Energi — Paul Williams (1978)
- Diet for a Small Planet — Frances Moore Lappe (1971)
- Foundations of Tibetan Mysticism — Lama Anagarika Govinda
- Hindu Mysticism — S. N. Dasgupta (1927)
- Mucusless Diet Healing System — Arnold Ehret (1976)
- Ramakrishna and His Disciples — Christopher Isherwood
- Songs of Milarepa — Milarepa
- The Diamond Sutra and the Sutra of Huineng — Wong MouLam (1969)
- The Lazy Man's Guide to Enlightenment — Thaddeus Golas
- Cosmic Consciousness — Richard Maurice Bucke
- King Lear — William Shakespeare (1605)
- Meetings with Remarkable Men — G.I. Gurdjieff
- The Business Value of Computers — Paul A Strassmann
- The Collected Poems of Dylan Thomas — Dylan Thomas (1952)
- The Essene Gospel of Peace — Edmond Bordeaux Szekely
- The Way of White Clouds — Lama Anagarika Govinda
