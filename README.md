# HomeWorth – House Price Analysis and Prediction

HomeWorth is an educational house-price analysis website. It includes house-price prediction, quote comparison, area exploration, a personal dashboard and a profile page.

## New dashboard and SQL account features
- Dashboard: count of saved searches, latest estimate and recent activity.
- Profile: account name, email and account creation date.
- Registration and login use a Flask backend and MySQL database.
- Each prediction and quote check is saved against the signed-in user's ID. A user can only retrieve their own history.
- Passwords are stored as salted hashes using Werkzeug; raw passwords are never stored.

## 1. Requirements
- Python 3.10 or newer
- MySQL Server 8+ and MySQL Workbench
- VS Code (recommended)

## 2. Create the database in MySQL Workbench
1. Start MySQL Server and open MySQL Workbench.
2. Open `schema.sql` in Workbench.
3. Execute the complete script (lightning button). It creates `homeworth_db`, `users` and `search_history`.

`users` stores account information and password hashes. `search_history` stores each user's predictions and quote checks. Its `user_id` foreign key links a search to its owner.

## 3. Configure the application
Open a terminal in this project folder and install packages:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Set the MySQL credentials in PowerShell (replace the password with your local MySQL password):

```powershell
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_USER="root"
$env:DB_PASSWORD="YOUR_MYSQL_PASSWORD"
$env:DB_NAME="homeworth_db"
$env:SECRET_KEY="replace-with-a-long-random-secret"
```

Do not upload your real database password or secret key to GitHub. For a shared deployment, use the hosting provider's environment-variable settings and a hosted MySQL-compatible database.

## 4. Run the website

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser. Do not open `index.html` directly for SQL login/history because the API requires the Flask server.

## 5. Verify the database
After registering, run in Workbench:

```sql
USE homeworth_db;
SELECT id, name, email, created_at FROM users;
SELECT user_id, search_type, area, bedrooms, bathrooms, area_sqft,
       estimated_price, quoted_price, verdict, created_at
FROM search_history
ORDER BY created_at DESC;
```

To verify individual records, compare `user_id` in `search_history` with `id` in `users`.

## 6. GitHub and deployment note
The upgraded version is no longer a GitHub-Pages-only static website. GitHub Pages cannot run the Flask API or connect privately to MySQL. To use SQL login and shared account history online, deploy the Flask application to a Python-capable host and use a hosted database. Keep database credentials in environment variables. You can still use GitHub to store the source code.

## Existing data-science pipeline
- `house_pipeline.py`: data cleaning, feature engineering, multiple linear regression and chart generation.
- `index.html`: frontend, embedded trained model values and JavaScript prediction/visualisation.
- `data/`: original and cleaned CSV files.

Python trains the model offline; the browser-side JavaScript applies the embedded coefficients for an estimate. The quote checker is a rule-based comparison, not a second ML model.

## Project limitations
The dataset is not verified Bengaluru transaction data. Area labels are illustrative groups and the extra 4× price multiplier is a presentation assumption, not a measured market adjustment. Predictions are educational estimates, not certified valuations. The local development Flask secret key is only a placeholder; set a strong secret for deployment and use HTTPS.


## 7. Online deployment (important)

This upgraded version uses Flask (Python) plus MySQL. **GitHub Pages cannot run the Flask backend**, so GitHub Pages alone will not support registration, login, profile data or per-user search history.

### Recommended simple route: Render web service + a reachable MySQL database

1. Push this project folder to a GitHub repository.
2. In Render, choose **New → Web Service**, connect the repository and select the project root folder (`HomeWorth_4x_adjusted` if the ZIP's outer folder is committed).
3. Set:
   - Runtime: **Python 3**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
4. Add environment variables in Render:
   - `DB_HOST` = database host
   - `DB_PORT` = database port
   - `DB_USER` = database username
   - `DB_PASSWORD` = database password
   - `DB_NAME` = database name
   - `SECRET_KEY` = a long random secret
   - `COOKIE_SECURE` = `1`
5. Create the MySQL database with a provider that allows remote connections from the app. Run `schema.sql` against that hosted database (not just your laptop's local MySQL).
6. Deploy. Render gives the app a public `onrender.com` URL and redeploys when you push updates.

Render's free web services can sleep after inactivity, so the first visit after a quiet period may take a little time to wake up. Database hosting may have separate charges/limits. Keep database credentials in environment variables; never commit them to GitHub.

### If you only need a public visual demo

Use GitHub Pages for the static `index.html` only. It is the easiest static hosting option, but SQL login and saved user-specific history will not work there.

### Local MySQL Workbench vs online database

Your local Workbench database on your computer is not automatically available to a public Render website. For real online accounts and search history, the deployed Flask app must connect to an online MySQL database. You can still use Workbench as a client to inspect that hosted database if the database provider supplies a public connection endpoint and permits your IP address.
## Live Website

[Visit HomeWorth](https://homeworth-u8rl.onrender.com/)
