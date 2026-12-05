# Host setup (native QGIS, fonts, database service)

Only QGIS desktop runs natively (to design the template). Everything else runs in Docker.
Run these yourself; they need `sudo` for the QGIS part.

> The QGIS version below must equal the Docker tag in `docker-compose.yml`
> (`QGIS_TAG`). `make versions` fails when they differ.
> **Do not run section 1 until the QGIS version is approved** (docs/VERIFICATION.md §1).
> Commands assume the recommended **4.4.0**. For the 3.44.16 fallback, use
> `https://qgis.org/debian-ltr` and version `1:3.44.16+44resolute`.

## 1. QGIS desktop, exact version (Ubuntu 26.04 "resolute")

```bash
# Signing key (official quickstart)
sudo apt install -y gnupg software-properties-common wget
sudo wget -O /etc/apt/keyrings/qgis-archive-keyring.gpg \
  https://download.qgis.org/downloads/qgis-archive-keyring.gpg

# Repository (deb822 format)
sudo tee /etc/apt/sources.list.d/qgis.sources >/dev/null <<'EOF'
Types: deb
URIs: https://qgis.org/debian
Suites: resolute
Architectures: amd64
Components: main
Signed-By: /etc/apt/keyrings/qgis-archive-keyring.gpg
EOF

# Pin every QGIS package to the same version as the Docker image
sudo tee /etc/apt/preferences.d/qgis-pin >/dev/null <<'EOF'
Package: *qgis*
Pin: version 1:4.4.0+44resolute
Pin-Priority: 1001
EOF

sudo apt update
sudo apt install -y qgis python3-qgis qgis-plugin-grass
qgis --version          # expect 4.4.0
```

Upgrading later (e.g. to 4.4.1): change the version in `/etc/apt/preferences.d/qgis-pin`
**and** `QGIS_TAG` in `docker-compose.yml` in the same commit, then `make build versions`.

## 2. Fonts (same files as the Docker image)

```bash
mkdir -p ~/.local/share/fonts/mini-road-atlas
cp ~/projects/mini-road-atlas/qgis/fonts/*.ttf ~/.local/share/fonts/mini-road-atlas/
fc-cache -f ~/.local/share/fonts
fc-list | grep -i "NotoSans-" | grep mini-road-atlas    # 7 files expected
```

## 3. Database connection for QGIS (service `atlas`)

```bash
# Service file: host/port/db/user, no password
cp ~/projects/mini-road-atlas/qgis/pg_service.conf.example ~/.pg_service.conf

# Password file: take POSTGRES_PASSWORD from the project's .env
PW=$(grep '^POSTGRES_PASSWORD=' ~/projects/mini-road-atlas/.env | cut -d= -f2-)
echo "localhost:5433:atlas:atlas:${PW}" >> ~/.pgpass
chmod 600 ~/.pgpass
unset PW
```

Test (needs `make up` first): in QGIS, *Browser panel → PostgreSQL → New Connection*,
set **Service** = `atlas`, leave host/port/user/password empty, then *Test Connection*.
Or from a shell with the PostgreSQL client installed: `psql service=atlas -c 'select 1'`.

## 4. Git hooks (secret scan before every commit)

```bash
cd ~/projects/mini-road-atlas
make hooks          # git config core.hooksPath .githooks
```
