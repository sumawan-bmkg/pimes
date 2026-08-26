# PRE-DEPLOYMENT CHECKLIST — UBUNTU

> Run BEFORE touching `/opt/pimes`. Do not blind-install packages.

## STEP 0 — Snapshot

```bash
sudo tar -czf /opt/pimes_backup_pre_phase4_1.tar.gz /opt/pimes/laws
sha256sum /opt/pimes_backup_pre_phase4_1.tar.gz   # SAVE this hash
```

## STEP 1 — Environment audit (do NOT install yet)

```bash
lsb_release -a
python3 --version && which python3
psql --version
systemctl --version
nginx -v
python3 -c "import psycopg2; print('psycopg2', psycopg2.__version__)"
python3 -c "import torch; print('torch', torch.__version__)"
systemctl status postgresql
```

Record all outputs. Compare against:
- `python3 >= 3.10`
- `psycopg2 >= 2.9`
- `torch` version that loads `v95_pimes_optA.pth`
- PostgreSQL service ACTIVE

## STEP 2 — Service account

```bash
sudo useradd --system --home /opt/pimes --shell /usr/sbin/nologin laws
```

## STEP 3 — PostgreSQL role + database (explicit, NOT `createdb -U laws`)

Enter postgres superuser shell:

```bash
sudo -u postgres psql
```

Then execute:

```sql
CREATE ROLE laws LOGIN;
CREATE DATABASE phase4_telemetry OWNER laws;
```

Verify:

```bash
sudo -u postgres psql -d phase4_telemetry -c "SELECT current_database(), current_user;"
```

Target output:

```text
 current_database | current_user
------------------+--------------
 phase4_telemetry | postgres
```

(Connection as `laws` happens later via env file — see STEP 4.)

Authentication: ensure `pg_hba.conf` allows `laws` on `127.0.0.1` with scram-sha-256. Local-only; do NOT open PostgreSQL to external network.

## STEP 4 — Secrets (never on CLI, never in git)

```bash
sudo mkdir -p /etc/pimes
sudo cp phase4_deployment/deploy/env/phase4.env.template /etc/pimes/phase4.env
sudo chown root:laws /etc/pimes/phase4.env
sudo chmod 600 /etc/pimes/phase4.env
sudo nano /etc/pimes/phase4.env   # fill PGPASSWORD, API_SECRET
```

Set the `laws` password in PostgreSQL:

```bash
sudo -u postgres psql -c "ALTER ROLE laws PASSWORD '<from-env-file>';"
```

Generate password: `openssl rand -hex 32`

## STEP 5 — Package placement

```bash
sudo mkdir -p /opt/pimes/laws
sudo cp -r phase4_deployment /opt/pimes/laws/phase4_deployment
sudo chown -R laws:laws /opt/pimes/laws/phase4_deployment
```

## GATES

- [ ] Snapshot created + sha256 saved
- [ ] Environment audit recorded
- [ ] PostgreSQL ACTIVE
- [ ] `laws` role exists, LOGIN, password set
- [ ] `phase4_telemetry` database exists, OWNER=laws
- [ ] `laws` service account created
- [ ] `/etc/pimes/phase4.env` exists, chmod 600, secrets filled
- [ ] Package copied to `/opt/pimes/laws/phase4_deployment/`
