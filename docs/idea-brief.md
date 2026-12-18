---
status: Draft
owner: "stadnyk"
updated_at: "2026-12-18"
depth: "medium"
---

# Idea brief — rasp-telemetria

## 1. Raw idea

> це має бути пайтон застосунок телеметрії на распбері 4 та сенсорний екран
> додаток повинен мати лічильник часу (секундомір хвилини й секунди до тисячних), повинен давати команду на світлофор, який дає старт заїзду, опрацьовувати власний виділений GPIO пін до якого підключений "фініш" й по перетину на фініші зупиняти секундомір
> також має бути підключення до інтренет та інтеграція з телеграм ботом в який буде приходити одразу результат
> налаштування сесії заїздів має відбуватись через телеграм бота, там необхідно створювати сесію заїздів і реєструвати пілотів з їх номерами
> черга пілотів має відображатись на екрані распбері й також можна по натисканню обирати з черги хто зараз буде їхати, а чергу можна було скролити й переглядати, й щоб потім час заїзду записався саме обраному пілоту й відправився в бот
> також по приходу в бот результатів необхідно запитувати чи були штрафи й додавати їх до результату, якщо були, але розділяти - окремо час заїзду й окремо штрафи й окремо сума часу
> далі в боті повинна бути кнопка завершення заїздів та підрахунку результатів з виведенням дашборду чи статистики

## 2. Problem

Motorsport events with timed car runs currently have **no timing/registration system at all**
(owner-reported). There is no automated start signal, no electronic finish detection, and no
record of per-pilot run times, penalties and session standings.

Desired observable outcome (owner-reported): for each run, the start is given by a traffic light
the system controls, the finish is detected electronically, the run time (mm:ss.mmm) is attributed
to the pilot selected on the track-side screen, and the result reaches the organiser in Telegram
immediately; at the end of a session the organiser gets aggregated results.

The Raspberry Pi 4 + touchscreen + Python + Telegram bot combination is the owner's proposed
solution and a stated constraint (see §5), not part of the problem itself.

## 3. Users

- **Organiser / timekeeper in Telegram** (owner-reported): creates a session, registers pilots
  with their numbers, receives each result, enters penalties, closes the session and views the
  results/statistics.
- **Operator at the track-side touchscreen** (owner-reported): scrolls the pilot queue and selects
  who runs next; the system then starts the run.
- **Pilots / car drivers** (owner-reported): their times and penalties are recorded. Whether
  pilots interact with the bot themselves (e.g. see their own results) is **unknown**.
- Whether organiser and touchscreen operator are the same person is **unknown**.

## 4. Why now

No trigger or deadline established (owner-reported: "немає, створюю в довільному темпі").
The project is built at the owner's own pace; this argues for shipping a minimal working
timing loop first and adding the dashboard/statistics later, not for a big-bang release.

## 5. Out of scope

**Agreed exclusions (owner decisions, 2026-12-18):**

- **Offline operation.** No local queueing/resend of results; internet is mandatory and the
  system refuses to start runs without it. Reason: simpler system; owner accepts that a lost
  connection halts the event.
- **A start-line sensor / reaction-time measurement.** Run time starts at the green light;
  pilot reaction time is part of the result and false starts are not detected.
- **Official-grade (±0.001 s) timing.** Display is mm:ss.mmm, but the accuracy target is about
  ±0.01 s (club/amateur level). No dedicated hardware timer is planned.

**Owner-required constraints:**

- Python application on a Raspberry Pi 4 with a touchscreen.
- Telegram bot for session setup, pilot registration, results, penalties and session close.
- Traffic light (to be built by the owner): three LED sections; sequence red 1 → +1 s red 2 →
  +1 s red 3 → +1 s all three green, and timing starts at green. Driven by **4 GPIO outputs**
  (three red sections + green).
- Finish: a dedicated GPIO input from a laser/optical beam sensor (likely reflective: emitter
  in the housing, a reflector opposite) triggered on crossing.
- Start and finish are next to each other; finish sensor and traffic light may share one housing
  with the Pi and screen, or connect to it.
- Fully battery-powered.

## 6. Risks

Critique was **inline** (by the interviewer), not independent: the project is greenfield and
reversible, with no existing users, data or public contract to break.

1. **Timing accuracy of Python GPIO on a Pi 4 is assumed, not measured (weakest assumption).**
   The ±0.01 s target is believed reachable with kernel-timestamped GPIO edge events, but the
   end-to-end error (light switching delay + sensor response + edge detection under CPU load from
   the GUI and bot) is unknown. Reversible: if it misses, timing can move to a microcontroller
   without changing the bot or the screen.
2. **False finishes.** Start and finish share one place. Mitigated by the agreed minimum run time
   (lockout); remaining gap: a person or second car crossing the beam after the lockout stops the
   clock, so the operator needs a way to void/redo a run (see §8).
3. **Mandatory internet halts the event.** Accepted by the owner. Unclear what happens to a run
   that finishes while the connection is down (see §8).
4. **Hardware interfacing is owner-built.** GPIO pins are 3.3 V and can source only a few mA:
   LED sections need driver stages (transistors/MOSFETs or relays), and the sensor output must be
   level-shifted/isolated to 3.3 V. A wiring mistake can damage the Pi. Owner: stadnyk.
5. **Battery runtime is unknown.** A Pi 4 plus touchscreen plus LED light draws continuous power;
   whether a full event day fits one battery is unknown.
6. **Bot access control.** Anyone who finds the bot could create sessions or alter results
   unless access is restricted (see §8).

**Evidence ledger**

| Claim / question | Class | Source / origin | Finding / limit |
|---|---|---|---|
| No timing system exists today | owner-reported | interview answer 2 | — |
| Timing starts at green; no start sensor | owner-reported (decision) | answer 3 | — |
| Internet mandatory, no offline mode | owner-reported (decision) | answer 4 | — |
| ±0.01 s accuracy is sufficient | owner-reported (decision) | answer 5 | Requirement, not a measurement |
| Python on Pi 4 achieves ±0.01 s end-to-end | assumption | interviewer estimate | Not measured; no bench test yet |
| Traffic light: 3 LED sections, 4 GPIO outputs, 1 s steps | owner-reported | answer 6 | Light not built yet |
| Finish: laser/optical beam, reflector, next to start | owner-reported | answer 6 | Exact sensor model unknown |
| Battery-powered | owner-reported (constraint) | answer 6 | Runtime unknown |
| Min run time lockout for finish | owner-reported (decision) | answer 7 | — |
| Ranking by best run (time + penalties) | owner-reported (decision) | answer 8 | — |
| No deadline | owner-reported | answer 9 | — |

No external sources were consulted.

## 7. Recommendation

**Direction:** build the system in increments, timing loop first: (1) the light sequence + finish
input + on-screen stopwatch with the minimum-run-time lockout; (2) the pilot queue on the
touchscreen; (3) the Telegram bot: session, pilots with numbers, immediate result delivery,
penalty prompt with run time / penalties / total kept separate; (4) session close with ranking by
best run and the dashboard/statistics.

**Owner-accepted decisions (2026-12-18):** time starts at green; internet mandatory; ±0.01 s
accuracy; finish lockout via a per-session minimum run time with repeat triggers ignored;
ranking by best run (lowest time + penalties).

**Intended observable result:** at the track, the operator taps a pilot, the light counts down,
the clock stops when the car breaks the beam, and the result (run time, penalties, total)
appears in Telegram for that pilot; closing the session produces a ranked result.

**Main tradeoff:** a pure-Python Pi solution is cheap and simple but its timing accuracy is
assumed; a microcontroller timer would be more accurate but adds hardware and firmware.

**Rejected alternatives:** offline mode (owner: simplicity over resilience); start-line sensor
(owner: time from green is enough); hardware timer now (owner: ±0.01 s is enough).
Early bench test of GPIO timing is proposed as part of step (1), not as a prerequisite.

Owner accepted this direction on 2026-12-18.

Outcome: ready-for-roadmap

**Next action:** `/sdd:roadmap` to decompose the four increments into steps with dependencies.

## 8. Open questions

| Unknown | Consequence | Blocking? | Verification action | Owner |
|---|---|---|---|---|
| End-to-end timing error of Python GPIO on Pi 4 | If above ±0.01 s, timing must move to a microcontroller | nonblocking | Bench test: generate edges with a known interval, compare measured times, under GUI + bot load | stadnyk |
| How to void/redo a run after a false finish | Without it a bad result stays recorded | nonblocking | Decide in specify | stadnyk |
| A run finishing while internet is down | Result could be lost even though the event halts | nonblocking | Decide in specify | stadnyk |
| Who may control the bot (organiser only? several judges? pilots read-only?) | Anyone could change sessions/results | nonblocking | Decide in specify | stadnyk |
| Penalty input format (seconds? per-cone count? DNF/DSQ?) | Shapes the penalty prompt and totals | nonblocking | Decide in specify | stadnyk |
| Are organiser and screen operator the same person? | Affects where actions live (bot vs screen) | nonblocking | Decide in specify | stadnyk |
| Battery runtime for an event day | System may die mid-event | nonblocking | Measure power draw of the assembled unit | stadnyk |
