# Portfolio release candidate

Verified locally on Windows, Python 3.14.2 and Django 5.2.20.

- Redesigned responsive, keyboard-accessible dashboard and landing page; accurate terminology and explicit synthetic references.
- Explainable inclusive temperature/salinity matching; input validation including missing, nonfinite and out-of-range values.
- Account-owned records, validated authentication and CSRF, safe template rendering and CSV formula neutralization, no guessed coordinates, opt-in external map links and local coordinate plot.
- Repeatable seed, optional unverified original reference profiles, migrations, pinned dependencies, CI and deployment guide.
- 15 automated Django tests passed. Clean migration from empty database, no pending migrations, Django system checks and production `check --deploy` passed. Bandit 1.9.4 reported no issues in scanned application source; pip-audit 2.10.1 found no known vulnerabilities in the five pinned runtime packages.
- Live loopback HTTP smoke verified public matching, signup, record save, plot HTML, CSV export, sign-out and denied anonymous record read. Temporary synthetic account removed afterward.

Not verified: visual browser screenshot (browser connector unavailable), Aikido scan (MCP unavailable), production traffic, real species advice, live sensor data or cloud deployment. Static analysis and dependency audit are not security guarantees. Deployment still requires operator-owned HTTPS, reverse-proxy login rate-limiting and persistent storage. No public changes made.
