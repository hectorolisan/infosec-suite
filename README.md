# infosec-suite

Network reconnaissance, IP geolocation and email OSINT from the terminal, with a local web dashboard to review the results.

- **Nmap** — open ports, services, versions and known CVEs. Without it, a built-in TCP scanner takes over.
- **ipwho.is** and **ipinfo.io** — country, city, ISP and coordinates of any public IP, yours included. No API key.
- **holehe** — services where an email is registered; **sherlock** (optional) — public profiles of a username.
- **Flask** — read-only dashboard, reachable only from your own computer.
- **rich** — colored tables in the terminal.
- **pytest** + **Ruff** — unit tests, lint and format.

> For educational use, your own systems and environments with explicit authorization only.

![cover](./public/cover.webp)

## Requirements

- Python 3.10 or higher
- pip (Python package manager)
- [Nmap](https://nmap.org/download) in the `PATH` (optional): versions and `--vuln`

## Installation

1. Clone the repository:

```bash
git clone git@github.com:hectorolisan/infosec-suite.git
cd infosec-suite
```

2. Create a virtual environment:

```bash
python -m venv .venv
```

3. Activate it:

```bash
source .venv/bin/activate     # Linux/macOS
.venv\Scripts\activate        # Windows
```

4. Install the dependencies:

```bash
pip install --require-hashes -r requirements.txt
pip install sherlock-project==0.16.2     # optional, for --username
```

## Project Structure

```
infosec-suite/
├── .github/workflows/
│   └── ci.yml               # Audit, lint and tests
├── output/                  # Saved results (created on first use, not versioned)
├── public/
│   └── cover.webp
├── src/
│   ├── static/              # Styles, scripts and self-hosted fonts
│   ├── templates/           # Dashboard pages
│   ├── email_osint.py       # holehe and sherlock
│   ├── ip_locator.py        # Public IP detection and geolocation
│   ├── port_scanner.py      # Nmap and the built-in TCP scanner
│   ├── storage.py           # Reads and writes the JSON history
│   └── web.py               # Flask dashboard
├── tests/
├── main.py                  # Entry point: scan, ip, email, ui and clear
├── decorators.py            # Error handling and styled messages
├── requirements.in          # Direct dependencies
├── requirements-dev.in      # Adds the tests and the linter
├── requirements*.txt        # Every version locked with its hash, generated from the .in files
├── pyproject.toml           # Ruff and pytest settings
├── AGENTS.md
├── LICENSE
└── README.md
```

### Dependencies

- `flask`: local dashboard
- `holehe`: checks where an email is registered
- `httpx` and `trio`: requests of the holehe checks
- `rich`: terminal colors and tables

## Usage

| Command                                          | Action                                                        |
| :----------------------------------------------- | :------------------------------------------------------------ |
| `python main.py scan <target>`                   | Scans the ports of an IP or host name                         |
| `python main.py scan <target> --vuln`            | Also looks for known vulnerabilities (needs Nmap, slower)     |
| `python main.py ip <ip>`                         | Locates a public IP                                           |
| `python main.py ip --me`                         | Shows your own public IP and its location, without saving it  |
| `python main.py email <email>`                   | Lists the services where an email is registered               |
| `python main.py email <email> --username <user>` | Also looks for the profiles of a username (needs sherlock)    |
| `python main.py ui [--port 8000]`                | Starts the dashboard and shows the link to open it            |
| `python main.py clear`                           | Deletes the saved results, after a confirmation               |
| `pytest`                                         | Runs the tests (needs `requirements-dev.txt`)                 |
| `ruff check .` and `ruff format .`               | Lint and format (needs `requirements-dev.txt`)                |

### Limits

- The built-in scanner checks the ports 1 to 1024 and 20 other common ones, without versions. Nmap checks its 1000 most common ports.
- Many services block holehe or have changed since its last release, in 2022. Those are counted as "sin respuesta fiable", neither found nor discarded.
- The holehe checks based on password recovery are off, because they can alert the owner of the account.

### Privacy

- The dashboard only opens with the link that the terminal shows, which changes on each start. Other accounts of the same computer cannot read it.
- On Linux and macOS, only your account can read `output/`. On Windows, it keeps the permissions of the project folder.
- The queried IP goes to ipwho.is or ipinfo.io, and the email or username to each service checked.
- The maps are loaded from OpenStreetMap, which receives the approximate coordinates and your IP. The dashboard loads the one of your own IP when it opens.

## Output

Each result is saved as a JSON file in `output/`, which the dashboard reads. `python main.py clear` deletes them all.

## License

MIT (see [LICENSE](LICENSE)). holehe is a separate dependency under GPL-3.0. The fonts are under the SIL Open Font License, included in `src/static/fonts/`.

---

Developed by Héctor Olivares Sánchez.

Inspired by [ScouterNmap](https://github.com/BraVRom/ScouterNmap), [holehe](https://github.com/megadose/holehe) and [sherlock](https://github.com/sherlock-project/sherlock).
