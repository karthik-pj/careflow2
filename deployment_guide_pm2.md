# Production Deployment: Git + PM2 (No Nginx)

This guide uses **Git** to move your code and **PM2** to keep your apps running 24/7 on your IONOS server.

## 1. Local Machine: Prepare Git
Since your local machine is missing Git, download it here: [git-scm.com](https://git-scm.com/download/win).
Once installed, push your code to a private repository (e.g., GitHub):
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/careflow.git
git push -u origin main
```

## 2. IONOS Server: Install Requirements
Log in to your IONOS server via SSH and run:
```bash
sudo apt update
sudo apt install -y python3-pip python3-venv nodejs npm git postgresql
# Install PM2 globally
sudo npm install -g pm2
```

## 3. IONOS Server: Clone and Setup
```bash
cd /var/www/careflow/careflow2
git clone https://github.com/yourusername/careflow.git .

# Setup Backend
cd careapp/backend
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp .env.example .env # Then edit your .env with production DB details

# Setup CareSet
cd ../../CareSet_new
python3 -m venv venv
./venv/bin/pip install -r requirements.txt psycopg[binary]
cp .env.example .env # Match JWT secrets with Backend
```

## 4. Launch with PM2 (Auto-Restart)
We will use PM2 to start all three parts of your app and keep them alive.

```bash
# 1. Start CareApp Backend
cd /var/www/careflow/careflow2/careapp/backend
pm2 start "./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 2020" --name "careapp-backend"

# 2. Start CareSet Streamlit
cd /var/www/careflow/careflow2/CareSet_new
pm2 start "./venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0" --name "careset-app"

# 3. Start Frontend (Serve the production build)
cd /var/www/careflow/careflow2/careapp/frontend
npm install
npm run build
# Use 'serve' to host the static files on port 80 (standard web port)
sudo npm install -g serve
pm2 start "serve -s dist -l 80" --name "careflow-frontend"
```

## 5. Make it Permanent
To ensure these apps start even if the server reboots:
```bash
pm2 save
pm2 startup
# (Copy and paste the command PM2 gives you in the terminal)
```

## 6. How to monitor your apps
*   `pm2 status` - See all running apps.
*   `pm2 logs` - See live errors or logs.
*   `pm2 restart all` - Restart everything after a code update.

## 7. Updating your code
When you make changes locally:
1. `git push` (locally)
2. `git pull` (on the server)
3. `pm2 restart all` (on the server)
