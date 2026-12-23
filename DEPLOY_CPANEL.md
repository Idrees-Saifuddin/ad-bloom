# Deploying apps on our cPanel server

For Ad Bloom and any later subdomain. The server runs cPanel with Apache and MariaDB.
`USER` means your cPanel username. Run commands in cPanel → Terminal unless a step says **root** (SSH or WHM → Terminal).

## Quick deploy: how Ad Bloom is deployed now
1. Pull `main` into `public_html/ad-bloom.amafhhsolz.com` (it creates an `ad-bloom` folder the first time).
2. Move all files, including hidden ones, from `ad-bloom/` to the subdomain folder, then remove the empty `ad-bloom` folder. Do not overwrite your `.env`, `.htaccess` or `.well-known`.
3. Restart the backend, or it keeps running the old code (see Part 1 to find how).
4. If the website changed, do Part 6: pulling code does not rebuild the pages.
5. Do the checks in Part 8.

The parts below are a safer layout, optional for Ad Bloom and recommended for new subdomains.

## The layout to use
```
/home/USER/apps/APP/                          code, .env, venv   (NOT on the web)
/home/USER/public_html/SUBDOMAIN/             built website files only
```
Never clone a repository into `public_html`. Anything there can be served to the public if one rule is wrong.

## Register of apps (add a line for each new one)
| App | Subdomain | Port | Service name | Database |
|---|---|---|---|---|
| Ad Bloom | ad-bloom.amafhhsolz.com | 7860 | adbloom | USER_adbloom |
| next app | | 7861 | | |

Every backend needs its own port. Check one is free with `ss -ltn | grep :7861` (no output means free).

## Part 1: First, see how Ad Bloom runs today
The site was set up earlier, so look before changing anything. As **root**:
```bash
ss -ltnp | grep uvicorn                  # port and process number (PID)
ls -l /proc/PID/cwd                      # folder it runs from
cat /proc/PID/cgroup                     # a ".service" name means systemd
ps -o user,ppid,cmd -p PID
crontab -l -u USER
cat /home/USER/public_html/ad-bloom.amafhhsolz.com/.htaccess
grep -rn "7860" /etc/apache2/conf.d/ /home/USER/public_html/ad-bloom.amafhhsolz.com/.htaccess
```
This shows how it starts and where Apache is told to use it (in `.htaccess` or in an Apache file). Write it down.

## Part 2: Back up
```bash
cd ~ && tar czf adbloom-backup-$(date +%F).tar.gz public_html/ad-bloom.amafhhsolz.com
chmod 600 adbloom-backup-*.tar.gz        # it contains your .env
```
Keep it outside `public_html`.

## Part 3: Put the code in the right place
```bash
mkdir -p ~/apps && cd ~/apps
git clone https://github.com/Idrees-Saifuddin/ad-bloom.git adbloom
cd adbloom && git switch main            # or the branch you want live
cp ~/public_html/ad-bloom.amafhhsolz.com/backend/.env backend/.env
chmod 600 backend/.env
curl -LsSf https://astral.sh/uv/install.sh | sh && source ~/.local/bin/env
cd backend
uv venv --python 3.11 venv
uv pip install --python venv/bin/python -r requirements.txt
```
If `backend/.env` is not in that place, find it with `find ~ -name .env -path "*backend*"`.

## Part 4: Start the backend as a service (root)
Create `/etc/systemd/system/adbloom.service`:
```ini
[Unit]
Description=Ad Bloom API
After=network.target mariadb.service

[Service]
User=USER
WorkingDirectory=/home/USER/apps/adbloom/backend
ExecStart=/home/USER/apps/adbloom/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7870 --workers 1
Restart=always

[Install]
WantedBy=multi-user.target
```
Start it on the temporary port 7870 so the live site keeps working while you test:
```bash
systemctl daemon-reload && systemctl start adbloom
sleep 60; curl http://127.0.0.1:7870/health     # expect {"status":"ok"}
journalctl -u adbloom -n 50                     # errors appear here
```
When it is healthy: stop the **old** process (the way Part 1 showed: its service, cron line or `kill PID`, and remove whatever restarts it), change `7870` to `7860` in the file, then:
```bash
systemctl daemon-reload && systemctl restart adbloom && systemctl enable adbloom
```
The site is down for about a minute during this.

## Part 5: Point Apache at the backend
If Part 1 showed that Apache already forwards to port 7860 and the site works, **change nothing**.

For a new subdomain, as **root**, create `/etc/apache2/conf.d/userdata/ssl/2_4/USER/SUBDOMAIN/app.conf`
(make the same file under `std/2_4/...` for plain HTTP):
```apache
ProxyPreserveHost On
ProxyTimeout 300
ProxyPass        /api    http://127.0.0.1:PORT/api
ProxyPassReverse /api    http://127.0.0.1:PORT/api
ProxyPass        /static http://127.0.0.1:PORT/static
ProxyPassReverse /static http://127.0.0.1:PORT/static
ProxyPass        /health http://127.0.0.1:PORT/health
```
```bash
/scripts/rebuildhttpdconf && /scripts/restartsrv_httpd
```
If proxying fails, enable `mod_proxy` and `mod_proxy_http` in WHM → EasyApache 4.

## Part 6: Build and upload the website (on your computer)
```bash
git switch main && git pull
cd frontend && npm install
STATIC_EXPORT=1 NEXT_PUBLIC_API_URL=https://ad-bloom.amafhhsolz.com npm run build
cd out && zip -r ../site.zip .
```
`STATIC_EXPORT` needs the `next.config.ts` from `plan/phase2`. File Manager → the subdomain folder → upload `site.zip` → Extract (overwrite).

## Part 7: Clean the web folder
Only after the new backend works and you have the backup. In File Manager turn on **Settings → Show Hidden Files**.
Remove from the subdomain folder: `backend/`, `frontend/`, `.git/`, `.env*`, `*.md` and other source files.
**Keep:** `.htaccess`, `.well-known/` (used for HTTPS certificates), and the built site (`index.html`, `_next/`, `brand/`, icons).

## Part 8: Check
- [ ] The site opens, and one ad generates from start to finish
- [ ] `/health` shows ok
- [ ] `/.env`, `/backend/.env` and `/.git/config` show Forbidden or Not Found, never contents. Try them through `amafhhsolz.com/ad-bloom.amafhhsolz.com/` too
- [ ] `systemctl status adbloom` is active

## Updating later
```bash
# server
cd ~/apps/adbloom && git pull
cd backend && uv pip install --python venv/bin/python -r requirements.txt
sudo systemctl restart adbloom     # or ask whoever has root
```
Then repeat Part 6 if the website changed.

**Go back to the previous version:** `cd ~/apps/adbloom && git log --oneline`, then `git checkout COMMIT_ID` and restart. Return with `git switch main`. For the website, extract the earlier zip again.

## Adding another subdomain
1. cPanel → Domains → Create a new domain (subdomain) → note its folder.
2. Add a line to the register above and pick a free port.
3. Code goes in `~/apps/NEWAPP`; only built files go in the subdomain folder.
4. Copy Part 4 (new service name, folder, port) and Part 5 (new subdomain, port).
5. cPanel → SSL/TLS Status → Run AutoSSL.
6. Database, if needed: cPanel → MySQL Databases → create database and user → add user to database.

A plain HTML or PHP site needs none of Parts 4 and 5: upload it to its folder.
