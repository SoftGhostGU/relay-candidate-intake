# Synthetic sample verification

Verified with Python 3.12, FastAPI, Node, and Playwright desktop Chromium (headless Chromium 140). Built with npm run build, then ran contract.py and smoke.mjs against the same local HTTP server using test-local.sh.

- **24 HTTP contract checks passed:** agent session/auth; consent before data collection; consent receipt; progress 1/7 to 7/7; sourced and missing-policy behavior; station and booking contract; cancellation and reschedule; view/correct/export/revoke; revoked token rejected; OpenAPI endpoint shape.
- **11 Chromium scenarios passed:** consent/decline with no session; source channel and receipt; 10 seconds offline then back online and reload with progress still 2/7; all seven questions and a sourced policy answer; station, confirm, reschedule and cancel; data correction/export/revocation; human handoff receipt; minor guard; 375, 390 and 414 px layout checks at default and 150% browser root font size. At each responsive checkpoint scroll width equaled viewport width.
- Candidate screenshots are captured from the running synthetic application. 150% is a browser emulation, not a physical iPhone/Android system font setting.
- Docker Compose files are included; Docker is not installed on this test host, so an independent clean Compose run remains to be verified. No production vault, speech service, real demographic data, domestic model, or measured 4G timing was used.
