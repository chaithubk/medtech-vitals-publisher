# Development setup

Moved from the root README. Dev container, Git authentication and local CI checks.

## Dev Container Setup

The dev container (`Dockerfile` + `.devcontainer/devcontainer.json`) provides a
fully self-contained environment — no external broker or manual install needed.

What happens automatically on container start:
- Mosquitto is installed in the image during build.
- On every container start, `postStartCommand` writes a Mosquitto config and
  launches the broker:
  - Port **1883** — standard MQTT (TCP), used by the simulator.
  - Port **9001** — MQTT over WebSocket, used for browser-based inspection.
- Both ports are forwarded to your host by VS Code so you can reach them on
  `localhost` from Windows/macOS.

## Clean Setup Checklist

Use this flow when opening the repo in a fresh dev container.

### 1. Prepare Git authentication in WSL

The container should use your WSL `ssh-agent`. Your private keys stay in WSL;
the container only uses the forwarded agent for signing SSH requests.

In WSL, make sure an agent is running and your key is loaded:

```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519_xyz
ssh-add -l
```

### 2. Use a canonical Git remote in the container

Inside the container, prefer the standard GitHub remote format:

```bash
git remote set-url origin <git-ssh-url>
```

### 3. Reopen or rebuild the dev container

After your WSL agent is ready, reopen the folder in the container or rebuild the
container so VS Code can forward the SSH agent into the container session.

### 4. Verify Git auth inside the container

```bash
echo "$SSH_AUTH_SOCK"
ssh-add -l
ssh -T git@github.com
```

### 5. Verify the local broker and app

```bash
python -m pytest -q
export MEDTECH_VITALS_SCHEMA="$(python scripts/contract_schemas.py)/vitals/vitals.schema.json"
python -m src --scenario healthy
```

### 6. Local CI parity checks

Run all CI-equivalent local checks (with safe auto-fixes) using:

```bash
bash tools/check_ci.sh
```

## SBOM

Each GitHub release has `medtech-vitals-publisher-<version>.spdx.json` attached: an SPDX 2.2 list of every package
in the image, with the image digest, for audit tools and scanners. `.packages.txt` is the same list
for people. `.github/actions/generate-sbom` writes it, and CI runs the same
action on every pull request (artifact `sbom`).

CI then checks the SBOM for known vulnerabilities with Grype (`.github/actions/scan-sbom`), including
the Debian packages that pip-audit does not see. A release does the same for the published image.
The fixes to make are listed on the **Summary** page of the run, and in the artifact `vulnerability-report`
of a release. It reports only and blocks nothing. To change that, see `vulnerability-report` in `release.yml`.

## Tech Stack

- Python 3.12+
- paho-mqtt (MQTT client)
- Mosquitto 2.x (MQTT broker, bundled in dev container)
- pytest (testing)
- Docker / VS Code Dev Containers
