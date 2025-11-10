# Quick Setup Guide

Follow these steps to get the visa status automation running:

## 1. Get Pushover Credentials (5 minutes)

1. Go to https://pushover.net/
2. Sign up for an account (free 30-day trial)
3. Note your **User Key** from the dashboard
4. Click "Create an Application/API Token"
   - Name: "Visa Status Monitor" (or any name)
   - Click "Create Application"
5. Note your **API Token/Key**

## 2. Prepare Your Visa Information

You'll need these from your visa application confirmation:
- **Acceda ID**: A number you received in your confirmation email
- **Birth Year**: Your year of birth (4 digits)
- **Tramite Type**: Usually "VISADO" for visa applications

## 3. Local Setup (Optional - for testing)

```bash
# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env and add your credentials
# PUSHOVER_TOKEN=your_token_here
# PUSHOVER_USER=your_user_key_here

# Edit test_updated.py and add your visa info (lines 526-531)
# 'acceda_id': 'YOUR_ACCEDA_ID',
# 'birth_year': 'YYYY'

# Test run
python check_visa_status.py
```

## 4. GitHub Actions Setup (Recommended)

### A. Upload to GitHub
```bash
# Create a new repository on GitHub
# Then:
git init
git add .
git commit -m "Initial commit: Visa status automation"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### B. Add Secrets
1. Go to your repository on GitHub
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add two secrets:
   - Name: `PUSHOVER_TOKEN`, Value: Your Pushover API token
   - Name: `PUSHOVER_USER`, Value: Your Pushover user key

### C. Update Your Visa Details
1. Edit `test_updated.py` on GitHub
2. Go to lines 526-531
3. Replace placeholders with your info:
   ```python
   form_data = {
       'tramite_type': 'VISADO',
       'identifier': '',
       'acceda_id': '12345678',  # YOUR ACCEDA ID
       'birth_year': '1990'       # YOUR BIRTH YEAR
   }
   ```
4. Commit changes

### D. Enable the Workflow
1. Edit `.github/workflows/check_visa.yml`
2. Find lines 3-7 (they're commented out)
3. Uncomment them by removing the `#`:
   ```yaml
   on:
     schedule:
       - cron: '*/10 * * * *'
     workflow_dispatch:
   ```
4. Commit and push

### E. Test It!
1. Go to **Actions** tab
2. Click **Visa Status Check**
3. Click **Run workflow** → **Run workflow**
4. Watch the logs
5. You should receive a Pushover notification!

## 5. Verify Everything Works

✅ **You should see:**
- Green checkmark in GitHub Actions
- Notification on your phone (Pushover app)
- Updated `visa_status.txt` in your repository

❌ **If something fails:**
- Check the Actions logs for errors
- Verify your secrets are set correctly
- Ensure your visa details are correct
- Make sure Pushover app is installed on your phone

## 6. Customize (Optional)

### Change timezone:
- Edit `check_visa_status.py`
- Line 107: Change `'Africa/Tunis'` to your timezone

### Change notification time:
- Edit `check_visa_status.py`
- Line 102: Change `now.hour == 18` (6 PM) to your preferred hour

### Change check frequency:
- Edit `.github/workflows/check_visa.yml`
- Line 5: Change `'*/10 * * * *'` (every 10 min) to your preference

## 7. Monitor Your Application

From now on:
- 🔄 Script runs automatically every 10 minutes
- 🔔 You get notified of ANY status changes immediately
- 📅 Daily summary at 6-7 PM on weekdays
- 📊 All checks are logged in `visa_status.txt`

## Need Help?

- Check `README.md` for detailed documentation
- Look at GitHub Actions logs for errors
- Common issues are covered in the Troubleshooting section

**Good luck with your visa! 🎉**
