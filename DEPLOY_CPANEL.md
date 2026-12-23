# Deploying Ad Bloom on our cPanel server

Follow the parts in order. Each block says **where** to run it and **what you should see**.
If you see something else, stop, copy the full message and ask for help (remove any keys first).

## 0. Where commands are run

| Label | What it means | How to open it |
|---|---|---|
| **[PC]** | Your own computer | VS Code → Terminal → New Terminal (Windows: use WSL / Ubuntu) |
| **[cPanel]** | The server, as your cPanel user | Log in to cPanel → search "Terminal" → open |
| **[ROOT]** | The server, as administrator | WHM → Terminal, or on your PC: `ssh root@amafhhsolz.com` |

Paste one block at a time and press Enter. A password does not show while you type it.

Words to replace: `USER` = your cPanel username (run `whoami` in **[cPanel]** to see it).

**[cPanel]** Run these two lines every time you open a new terminal. Later blocks use them:
```bash
SITE=$HOME/public_html/ad-bloom.amafhhsolz.com    # the subdomain folder
whoami; ls -a $SITE                               # shows your username and what is in the folder
```

## 1. Back up first
**[cPanel]** Saves a copy of the whole site, including `.env`.
```bash
cd ~ && tar czf adbloom-backup-$(date +%F-%H%M).tar.gz public_html/ad-bloom.amafhhsolz.com
chmod 600 adbloom-backup-*.tar.gz
ls -lh adbloom-backup-*
```
You should see a file ending in `.tar.gz`.

## 2. Get the code onto the server

### 2a. First time only
**[cPanel]**
```bash
cd $SITE
git clone https://github.com/Idrees-Saifuddin/ad-bloom.git ad-bloom   # downloads into a folder "ad-bloom"
shopt -s dotglob                     # include hidden files such as .git
mv -n ad-bloom/* .                   # move everything up; -n never overwrites your files
shopt -u dotglob
ls -a ad-bloom                       # see what was left behind
rmdir ad-bloom                       # removes it only if it is empty
git status
```
You should see `On branch main`. If `ad-bloom` is not empty, those files already existed in the folder: compare them before deleting.

### 2b. Every update after that
**[cPanel]**
```bash
cd $SITE
git status                # if it says "not a git repository", see the note below
git pull origin main
```
You should see `Already up to date` or a list of changed files. If git refuses because of local changes, run `git stash`, then pull again.

Note: "not a git repository" means the hidden `.git` folder was not moved. Back up (part 1), then run:
```bash
cd $SITE && git init -b main && git remote add origin https://github.com/Idrees-Saifuddin/ad-bloom.git
git fetch origin && git reset --mixed origin/main && git status
```
This reconnects git without changing your files.

## 3. Settings file (`.env`)
**[cPanel]**
```bash
cd $SITE/backend
ls -a .env || cp .env.example .env     # creates it only if missing
nano .env                              # edit; save with Ctrl+O then Enter; exit with Ctrl+X
chmod 600 .env                         # only you can read it
```
Lines to fill in:
```
GEMINI_API_KEY=...
CLOUDFLARE_API_TOKEN=...
CLOUDFLARE_ACCOUNT_ID=...
CORS_ORIGINS=https://ad-bloom.amafhhsolz.com
```
Extra keys (`GEMINI_API_KEY_2`, ...) work only after the key rotation code from `plan/phase2` reaches `main`.

## 4. Install the backend
**[cPanel]** First time, and again whenever `requirements.txt` changes.
```bash
command -v uv || curl -LsSf https://astral.sh/uv/install.sh | sh    # installs the "uv" tool
source $HOME/.local/bin/env
cd $SITE/backend
[ -d venv ] || uv venv --python 3.11 venv                          # private Python for this app
uv pip install --python venv/bin/python -r requirements.txt        # takes a few minutes
```
You should see a list of installed packages and no red `error`.

## 5. Start or restart the backend
The server keeps running old code until you do this.

### 5a. Find out how it runs now
**[ROOT]**
```bash
ss -ltnp | grep 7860          # shows the process number after "pid="
```
Put that number in place of `PID`:
```bash
ps -o user,ppid,cmd -p PID    # who runs it and with what command
ls -l /proc/PID/cwd           # from which folder
cat /proc/PID/cgroup          # a name ending ".service" means it is a service
```

### 5b. If it is a service
**[ROOT]** Use the name you saw, for example `adbloom`:
```bash
systemctl restart adbloom
systemctl status adbloom --no-pager     # should say "active (running)"
journalctl -u adbloom -n 50 --no-pager  # errors appear here
```

### 5c. If there is no service (create one, once)
**[ROOT]** Change `USER` in the first line, then paste the whole block:
```bash
U=USER
cat > /etc/systemd/system/adbloom.service <<UNIT
[Unit]
Description=Ad Bloom API
After=network.target mariadb.service

[Service]
User=$U
WorkingDirectory=/home/$U/public_html/ad-bloom.amafhhsolz.com/backend
ExecStart=/home/$U/public_html/ad-bloom.amafhhsolz.com/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7860 --workers 1
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
kill PID                                   # stop the old copy (number from 5a)
systemctl daemon-reload
systemctl enable --now adbloom
sleep 60; curl http://127.0.0.1:7860/health
```
You should see `{"status":"ok"}`. If the old process comes back by itself, find what starts it (`crontab -l -u USER`) and remove that line.

### 5d. If you have no root access
**[cPanel]**
```bash
pkill -u $(whoami) -f "uvicorn app.main:app.*7860"
cd $SITE/backend
nohup venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7860 --workers 1 > $HOME/adbloom.log 2>&1 &
sleep 60; curl http://127.0.0.1:7860/health; tail -n 30 $HOME/adbloom.log
```
To start it after a server reboot: run `crontab -e` and add this line (one line, with your username):
```
@reboot cd /home/USER/public_html/ad-bloom.amafhhsolz.com/backend && venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7860 --workers 1 >> /home/USER/adbloom.log 2>&1
```

## 6. Database
**Today's app does not use a database.** Do this when Phase 2 login and history (task E in `PHASE2_TODO.md`) is coded.

1. cPanel → **MySQL Databases** → *Create New Database*: type `adbloom` → Create. Its full name is `USER_adbloom`.
2. Same page → *Add New User*: name `adbloom`, click **Password Generator**, copy the password → Create User.
3. *Add User To Database*: choose that user and database → Add → tick **ALL PRIVILEGES** → Make Changes.
4. Test the login. **[cPanel]**
```bash
mysql -u USER_adbloom -p USER_adbloom -e "SELECT 1;"     # type the password; you should see a 1
```
5. Add to `.env` (**[cPanel]** `nano $SITE/backend/.env`):
```
DATABASE_URL=mysql+pymysql://USER_adbloom:PASSWORD@localhost/USER_adbloom?charset=utf8mb4
GOOGLE_CLIENT_ID=...
JWT_SECRET=...            # make one with: openssl rand -hex 32
DAILY_AD_LIMIT=20
```
If the password has `@ # / : ?`, generate one without them.

6. The task E code creates the tables itself at startup. Then redo parts 4 and 5 and check:
```bash
mysql -u USER_adbloom -p USER_adbloom -e "SHOW TABLES;"  # users, history, usage_daily
```
Back up the database: `mysqldump -u USER_adbloom -p USER_adbloom > $HOME/adbloom-db-$(date +%F).sql`

## 7. Build and upload the website
Pulling code on the server does **not** change the pages people see. Do this when the frontend changed.

**[PC]** Needs Node.js 22 from <https://nodejs.org>. In your project folder:
```bash
git switch plan/phase2 && git pull          # this branch has the STATIC_EXPORT setting
cd frontend
npm install
STATIC_EXPORT=1 NEXT_PUBLIC_API_URL=https://ad-bloom.amafhhsolz.com npm run build
cd out && zip -r ../site.zip . && cd ..     # creates frontend/site.zip
```
You should see `Exporting (2/2)`. If `zip` is missing: `sudo apt install zip`.

Then in cPanel → **File Manager** → `public_html/ad-bloom.amafhhsolz.com`:
1. Rename the old `_next` folder to `_next_old`.
2. **Upload** → choose `frontend/site.zip`.
3. Right-click `site.zip` → **Extract** → confirm overwrite. Then delete `site.zip`.
4. Open the site. If it works, delete `_next_old`.

## 8. Connect the web address to the backend
**Already working for Ad Bloom: skip this.** Needed only if `/health` fails in the browser but works with `curl` on the server, or for a new subdomain.

**[ROOT]** Change the first line, then paste:
```bash
U=USER; D=ad-bloom.amafhhsolz.com; P=7860
for kind in std ssl; do
  mkdir -p /etc/apache2/conf.d/userdata/$kind/2_4/$U/$D
  cat > /etc/apache2/conf.d/userdata/$kind/2_4/$U/$D/app.conf <<CONF
ProxyPreserveHost On
ProxyTimeout 300
ProxyPass        /api    http://127.0.0.1:$P/api
ProxyPassReverse /api    http://127.0.0.1:$P/api
ProxyPass        /static http://127.0.0.1:$P/static
ProxyPassReverse /static http://127.0.0.1:$P/static
ProxyPass        /health http://127.0.0.1:$P/health
CONF
done
/scripts/rebuildhttpdconf && /scripts/restartsrv_httpd
```
If it fails: WHM → EasyApache 4 → enable `mod_proxy` and `mod_proxy_http`. HTTPS: cPanel → SSL/TLS Status → Run AutoSSL.

## 9. Check everything
**[PC]** or **[cPanel]**
```bash
for p in health .env backend/.env .git/config; do
  echo "$p $(curl -s -o /dev/null -w '%{http_code}' https://ad-bloom.amafhhsolz.com/$p)"
done
```
You should see `health 200` and `403` or `404` for the other three. **A 200 on any private file means your keys are exposed:** block it and replace the keys.

Then open the site, upload a photo, and generate one ad.

## 10. Go back if something breaks
**[cPanel]**
```bash
cd $SITE && git log --oneline -5       # find the earlier commit ID
git checkout COMMIT_ID                 # then restart (part 5). Return later with: git switch main
```
To restore everything from the backup: `cd ~ && tar xzf adbloom-backup-DATE.tar.gz`

## 11. Adding another subdomain
1. cPanel → **Domains** → *Create A New Domain* → enter `name.amafhhsolz.com`. Note its folder.
2. Pick an unused port. **[cPanel]** `ss -ltn | grep :7861` shows nothing if 7861 is free.
3. Put the code in `$HOME/apps/name`, **not** in `public_html`. Upload only built website files to the subdomain folder.
4. Repeat parts 3, 4, 5c (new service name, folder and port) and 8 (new domain and port).
5. Need a database? Repeat part 6 with a new name.
6. A plain HTML or PHP site needs only step 1 and an upload.

| App | Subdomain | Port | Service | Database |
|---|---|---|---|---|
| Ad Bloom | ad-bloom.amafhhsolz.com | 7860 | adbloom | USER_adbloom |
