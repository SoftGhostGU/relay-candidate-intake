# Relay · Candidate Intake

A runnable, synthetic pre-award H5 sample. It is not a live recruiting service. No real names, phone numbers or identity documents should be entered. The client brief and private materials are not included.

## Run

On a clean machine with Docker and Compose:

```sh
docker compose up --build --wait
```

Open http://127.0.0.1:8180/?source_channel=poster_north . OpenAPI is at /docs. Demo service is bound to loopback in Compose and no paid API or cloud model is called.

For browser and contract verification from a checkout (Node 22+ and Python 3.12):

```sh
npm ci
npx playwright install chromium --only-shell
npm run build
python -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHON_BIN=.venv/bin/python sh test-local.sh
```

The test launcher starts a temporary local process and stops it after verification. The browser test writes width/font-scale screenshots to `evidence/`. On a clean Ubuntu CI host use `npx playwright install --with-deps chromium --only-shell` if OS libraries are missing.

## What to try

- **Entry and consent:** open the poster link. Declining opens a fixture telephone consultation route and does not create an application; accepting records server time and consent version. The API rejects attempted registration without consent.
- **Seven answers:** select the fixture alias, enter 1995-06, then choose an area, hours, e-bike, start window and delivery experience. The interface progress is returned by the mock API; only the opaque session credential is saved in local storage. The date-of-birth question asks for month and year only.
- **Network recovery:** after two questions, disconnect for ten seconds. Reconnect and reload. The third question should still be active and progress should still say 2/7. Unsubmitted free text is not queued or treated as saved.
- **Policy and interview:** a policy answer shows document and version. Choose a station and slot, confirm, reschedule and cancel. Numbers and locations in this demo are fictional and not operational.
- **My data:** view, correct, export, or revoke and delete. Confirming revocation invalidates the server token and clears browser storage.
- **Voice and support:** on-device speech recognition is offered only when the browser exposes the local-only control. Otherwise the browser gives a text-entry fallback; no cloud speech is invoked. The demo support link is a reserved fictional number.

## Boundaries

React/Vite H5 and a Python 3.12 FastAPI contract fixture. The mock deliberately keeps sessions in process memory (24-hour expiry and bounded storage) and never calls a real applicant vault, an LLM, a notification service, or a station. It is for frontend integration, not the parallel backend work. Recovery is demonstrated across client disconnect and reload, not a backend process restart. OpenAPI covers the fixture version of Task 1/3/5 routes; buyer endpoint mappings, real station navigation, consent wording and support details must be supplied after award. The Chinese mini-program is not part of this sample. Real-device checks, measured 4G first paint, and real microphone input should be verified with the buyer's target device matrix before delivery. Desktop Chromium viewport/font-scale emulation is never described as physical-device testing.

Interaction study references: GOV.UK Design System [Question pages](https://design-system.service.gov.uk/patterns/question-pages/) and [Check answers](https://design-system.service.gov.uk/patterns/check-answers/). No third-party design assets or source were copied.
