# FastAPI URL Shortener - Local Setup & AWS RDS Deployment Guide

This guide provides step-by-step instructions on how to set up, run, and test your FastAPI URL Shortener locally (using SQLite), followed by how to deploy it fully on AWS using **AWS RDS (PostgreSQL)** and **AWS App Runner / Elastic Beanstalk / EC2**.

---

## Part 1: AWS RDS PostgreSQL Database Setup

For a fully native AWS deployment, you will create a managed relational database on AWS RDS. This database will automatically have its tables initialized on your app's startup.

### Step 1: Create an RDS Instance
1. Sign in to the **AWS Management Console**.
2. Search for **RDS** in the search bar and select it.
3. Click **Create database** in the RDS dashboard.

### Step 2: Configure Database Settings
1. **Choose a database creation method:** Select **Standard create**.
2. **Engine options:** Select **PostgreSQL**.
3. **Templates:** Select **Free tier** (this guarantees you will not be charged under the AWS Free Tier, utilizing a `db.t3.micro` or `db.t4g.micro` instance).
4. **Settings:**
   - **DB instance identifier:** `url-shortener-db`
   - **Master username:** `postgres`
   - **Master password:** *Enter a secure, memorable password.*
5. **Instance configuration:** Ensure it is set to `db.t3.micro` or `db.t4g.micro` (free-tier eligible).
6. **Storage:** Keep the default `20 GiB` of General Purpose SSD (gp3) storage.

### Step 3: Configure Connectivity & Security
1. **Public access:** 
   - Select **Yes** if you want to connect to this database from your local computer during development (this is highly convenient for running tests locally).
   - *Note:* In a high-security enterprise setup, you would select No and route traffic purely internally within a VPC, but for your $100 credit development setup, Public Access = Yes is perfectly fine.
2. **VPC security group:** Select **Create new** and name it `rds-sg`.
3. **Database port:** Keep the default `5432`.
4. Click **Create database** at the bottom. The provisioning process takes about 3 to 5 minutes.

### Step 4: Configure Security Group Inbound Rules
To allow your local computer or AWS servers to talk to the database:
1. Once the database status changes to **Available**, click on `url-shortener-db`.
2. Under **Connectivity & security**, click on the security group link under **VPC security groups** (e.g., `rds-sg`).
3. Select the security group and click on **Edit inbound rules**.
4. Add a rule:
   - **Type:** PostgreSQL (5432)
   - **Source:** Select **My IP** (to allow your local machine to connect) and/or select **Anywhere-IPv4 (0.0.0.0/0)** or your App Runner security group.
5. Click **Save rules**.

### Step 5: Construct your `DATABASE_URL`
1. Go back to your RDS database dashboard and copy the **Endpoint** (e.g., `url-shortener-db.xxxxxx.us-east-1.rds.amazonaws.com`).
2. Construct your connection string using this format:
   ```text
   postgresql://postgres:YOUR_PASSWORD@YOUR_RDS_ENDPOINT:5432/postgres
   ```

---

## Part 2: Local Setup & Running the Application

For local development, you do not even need an internet connection! The app is configured to use a local **SQLite** database file by default, making setup instant.

### 1. Installation
Open your terminal (PowerShell, Command Prompt, or Bash) in the project directory:

```bash
# 1. Create a virtual environment
python -m venv venv

# 2. Activate the virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
.\venv\Scripts\activate.bat
# Linux/macOS:
source venv/bin/activate

# 3. Install required dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration
Create a `.env` file in the root directory by copying the example:

```bash
cp .env.example .env
```

Open `.env` in a text editor. By default, it is configured for local SQLite:
```ini
# Local Development (SQLite)
DATABASE_URL=sqlite:///./shortener.db

# To connect to AWS RDS locally, comment out the line above and uncomment below:
# DATABASE_URL=postgresql://postgres:PASSWORD@ENDPOINT:5432/postgres

# Security Configuration (Generate a secure hex key for production)
JWT_SECRET_KEY=e831fbb7d611894d812328ba3db56f05929b04870f7cf49f33cf2b694b2ab72a
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 3. Running Locally
Start the development server:

```bash
uvicorn app.main:app --reload
```

The database file `shortener.db` and all required tables will be **automatically created** on startup!
- **Interactive Swagger API Docs:** Open `http://localhost:8000/docs` in your browser to register accounts, authenticate, and shorten URLs.

---

## Part 3: AWS Deployment Guides

Since your database is hosted on AWS RDS, your FastAPI server can run completely stateless on AWS. Below are the best ways to deploy it.

---

### Option A: AWS App Runner (Highly Recommended & Easiest)
*AWS App Runner is a fully managed container service. It handles code builds, scaling, and SSL certificates automatically.*

#### Step 1: Connect your code to GitHub
Push your local code repository to a private or public GitHub repository.

#### Step 2: Create an App Runner Service
1. Open the **AWS Console**, search for **App Runner**, and click **Create Service**.
2. Under **Source**, select **Source code repository**.
3. Click **Add new** to connect AWS to your GitHub account, then select your `Fast-API-URL-Shortner` repository and `main` branch.
4. Under **Deployment settings**, choose **Automatic**. Click **Next**.

#### Step 3: Configure Build and Runtime
1. Select **Python 3** as the runtime.
2. In the **Build command** box, enter:
   ```bash
   pip install -r requirements.txt
   ```
3. In the **Start command** box, enter:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8080
   ```
4. In the **Port** box, enter `8080`. Click **Next**.

#### Step 4: Configure Service Settings & Environment Variables
1. Give your service a name (e.g., `url-shortener-api`).
2. Expand the **Environment variables** section and add the required variables:
   - `DATABASE_URL` = `postgresql://postgres:PASSWORD@YOUR_RDS_ENDPOINT:5432/postgres`
   - `JWT_SECRET_KEY` = `your-secure-jwt-key`
   - `JWT_ALGORITHM` = `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES` = `60`
3. Click **Next**, review the settings, and click **Create & Deploy**.

Within 3 to 5 minutes, AWS App Runner will build and launch your application, provisioning a secure HTTPS public endpoint automatically!

---

### Option B: AWS Elastic Beanstalk (Standard PaaS)
*AWS Elastic Beanstalk is a mature option for standard Python applications.*

#### Step 1: Add a Procfile
To tell Elastic Beanstalk how to run your FastAPI app, create a file named `Procfile` (without any extension) in your root directory:
```text
web: uvicorn app.main:app --host 0.0.0.0 --port 5000
```
*(AWS Elastic Beanstalk routes traffic to port 5000 by default for Python applications).*

#### Step 2: Create a ZIP Archive
Zip up the contents of the project directory. Ensure that `Procfile`, `requirements.txt`, `app/`, and `tests/` are at the root level of the ZIP file (do not wrap them in an outer folder).

#### Step 3: Launch on Elastic Beanstalk
1. In the **AWS Console**, search for **Elastic Beanstalk** and click **Create Application**.
2. Set **Application Name** to `url-shortener`.
3. Under **Platform**, select **Python** (choose the latest Python version, e.g., 3.11 running on Amazon Linux 2023).
4. Under **Application code**, select **Upload your code** and select the ZIP file you created.
5. Under **Preset**, select **Single instance** (free tier eligible). Click **Next**.
6. When you reach the **Configuration** step, edit the **Software / Environment properties** to add your environment variables:
   - `DATABASE_URL`
   - `JWT_SECRET_KEY`
   - `JWT_ALGORITHM`
   - `ACCESS_TOKEN_EXPIRE_MINUTES`
7. Submit and let AWS provision the Elastic Beanstalk environment.

---

### Option C: AWS EC2 (Traditional Virtual Machine - Manual Setup)
*If you want full control over your server, you can deploy on a single EC2 instance using Nginx and Systemd.*

#### Step 1: Launch an EC2 Instance
1. Launch a `t2.micro` or `t3.micro` EC2 instance using **Ubuntu Server**.
2. In your security group, allow **SSH (22)**, **HTTP (80)**, and **HTTPS (443)**.

#### Step 2: Setup Server and Code
SSH into the server, install Python dependencies and Nginx:
```bash
ssh -i "your-key.pem" ubuntu@your-ec2-public-ip
sudo apt update && sudo apt install -y python3-pip python3-venv nginx git
```

Clone your repository and initialize the environment:
```bash
git clone https://github.com/your-username/Fast-API-URL-Shortner.git
cd Fast-API-URL-Shortner
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create your `.env` file on the server and add your `DATABASE_URL` (pointing to your RDS instance) and your JWT security keys.

#### Step 3: Create Systemd Service
Create a background service to keep your FastAPI app running:
```bash
sudo nano /etc/systemd/system/fastapi.service
```

Paste the following configurations:
```ini
[Unit]
Description=FastAPI URL Shortener Application
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/Fast-API-URL-Shortner
ExecStart=/home/ubuntu/Fast-API-URL-Shortner/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable fastapi
sudo systemctl start fastapi
```

#### Step 4: Configure Nginx as Reverse Proxy
Route public web traffic on port 80 to your local FastAPI server running on port 8000:
```bash
sudo nano /etc/nginx/sites-available/fastapi
```

Paste the following config:
```nginx
server {
    listen 80;
    server_name your-ec2-public-ip-or-domain;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the configuration and restart Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/fastapi /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo systemctl restart nginx
```
Your service is now running publicly!
