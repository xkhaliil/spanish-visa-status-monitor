# 🔔 Spanish Visa Status Automation

Automated monitoring system for Spanish visa application status with Pushover notifications. This tool automatically checks your visa status on the Spanish consular website and sends you notifications when there are changes.

## 📋 Features

- ✅ **Automated Status Checking**: Runs every 10 minutes via GitHub Actions
- 🔔 **Instant Notifications**: Get push notifications via Pushover when your visa status changes
- 📅 **Daily Updates**: Receive a daily summary between 6-7 PM on weekdays
- 🤖 **CAPTCHA Solving**: Automatic CAPTCHA recognition using Tesseract OCR
- 📊 **Status History**: Maintains a complete history of all status checks
- 🌍 **Cross-Platform**: Works on Windows (local) and Linux (GitHub Actions)

## 🚀 Quick Start

### Prerequisites

1. **Pushover Account**: Sign up at [pushover.net](https://pushover.net/)
   - Get your User Key from the dashboard
   - Create an application to get an API Token

2. **GitHub Account**: For running automated checks via GitHub Actions

3. **Spanish Visa Application**: You need an active visa application with an Acceda ID

### Local Setup (Windows)

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd automations
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Tesseract OCR**
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Install to: `C:\Program Files\Tesseract-OCR\`
   - Or update the path in `test_updated.py` line 21

4. **Install Chrome WebDriver**
   - Download ChromeDriver matching your Chrome version
   - Place it in: `chromedriver/chromedriver-win64/chromedriver-win64/`
   - Or update the path in `test_updated.py` line 350

5. **Configure environment variables**
   - Copy `.env.example` to `.env`
   - Fill in your credentials:
     ```
     PUSHOVER_TOKEN=your_pushover_app_token_here
     PUSHOVER_USER=your_pushover_user_key_here
     ```

6. **Update your visa details**
   - Edit `test_updated.py` (lines 526-531)
   - Replace placeholder values with your actual visa information:
     ```python
     form_data = {
         'tramite_type': 'VISADO',
         'identifier': '',  # Usually empty for visas
         'acceda_id': 'YOUR_ACCEDA_ID',  # From your confirmation email
         'birth_year': 'YYYY'  # Your birth year
     }
     ```

7. **Run locally**
   ```bash
   python check_visa_status.py
   ```

### GitHub Actions Setup (Automated)

1. **Fork/Clone this repository to your GitHub account**

2. **Configure GitHub Secrets**
   - Go to: Settings → Secrets and variables → Actions
   - Add the following secrets:
     - `PUSHOVER_TOKEN`: Your Pushover application token
     - `PUSHOVER_USER`: Your Pushover user key

3. **Update your visa details**
   - Edit `test_updated.py` with your information (see step 6 above)
   - Commit and push the changes

4. **Enable the workflow**
   - Edit `.github/workflows/check_visa.yml`
   - Uncomment the schedule section (lines 4-7):
     ```yaml
     on:
       schedule:
         - cron: '*/10 * * * *'  # Run every 10 minutes
       workflow_dispatch:
     ```
   - Commit and push

5. **Verify it's working**
   - Go to: Actions tab in your repository
   - Click "Visa Status Check"
   - Click "Run workflow" to test manually
   - Check the logs to ensure everything works

## ⚙️ Configuration

### Timezone Settings

By default, the script uses `Africa/Tunis` timezone. To change it:

1. Edit `check_visa_status.py`
2. Find the timezone configuration (lines 93-98 and 107)
3. Replace `'Africa/Tunis'` with your timezone
   - Examples: `'Europe/Madrid'`, `'America/New_York'`, `'Asia/Tokyo'`
   - Full list: [TZ Database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)

### Notification Schedule

- **Status Change Alerts**: Sent immediately, 7 days a week
- **Daily Updates**: Sent between 6-7 PM on weekdays (Monday-Friday)

To modify the daily update time:
- Edit `check_visa_status.py`, line 102
- Change `now.hour == 18` to your preferred hour (24-hour format)

### Check Frequency

The workflow runs every 10 minutes by default. To change:
- Edit `.github/workflows/check_visa.yml`, line 5
- Modify the cron expression: `'*/10 * * * *'`
  - Every 5 minutes: `'*/5 * * * *'`
  - Every 15 minutes: `'*/15 * * * *'`
  - Every 30 minutes: `'*/30 * * * *'`

## 📁 Project Structure

```
automations/
├── .github/
│   └── workflows/
│       └── check_visa.yml          # GitHub Actions workflow
├── check_visa_status.py            # Main orchestration script
├── test_updated.py                 # Selenium automation & CAPTCHA solving
├── requirements.txt                # Python dependencies
├── visa_status.txt                 # Status history (auto-generated)
└── README.md                       # This file
```

## 🔧 Dependencies

- **selenium**: Browser automation (v4.15.2)
- **pytesseract**: OCR for CAPTCHA recognition (v0.3.10)
- **Pillow**: Image processing (v10.1.0)
- **pushover-complete**: Push notifications (v1.1.1)
- **python-dotenv**: Environment variables (v1.0.0)
- **pytz**: Timezone handling (v2023.3)

## 📝 How It Works

1. **Automated Check**: GitHub Actions triggers the script every 10 minutes
2. **Browser Automation**: Selenium opens the Spanish consular website
3. **Form Filling**: Automatically fills in your visa application details
4. **CAPTCHA Solving**: Tesseract OCR reads and solves the CAPTCHA
5. **Status Retrieval**: Extracts the current visa status
6. **Change Detection**: Compares with previous status
7. **Notification**: Sends Pushover notification if status changed or during daily update window
8. **History Logging**: Saves status to `visa_status.txt` with timestamp

## 🔒 Privacy & Security

- **Sensitive Data**: Never commit your `.env` file or hardcode credentials
- **GitHub Secrets**: Use GitHub Secrets for storing API tokens
- **Public Repositories**: Remove all personal data before making public
- **Form Data**: Your visa details are only stored in your repository

## 🐛 Troubleshooting

### Common Issues

**1. CAPTCHA Recognition Fails**
- Tesseract may not recognize all CAPTCHAs correctly
- The script retries up to 10 times
- Check Tesseract installation path

**2. ChromeDriver Issues**
- Ensure ChromeDriver version matches your Chrome browser
- Update the path in `test_updated.py` if needed
- On GitHub Actions, ChromeDriver is auto-managed

**3. No Notifications Received**
- Verify Pushover credentials are correct
- Check GitHub Secrets are properly set
- Look at workflow logs for error messages

**4. Workflow Not Running**
- Ensure the schedule section is uncommented
- GitHub may delay scheduled workflows during high load
- Repository must have recent activity (auto-disabled after 60 days of inactivity)

### Debug Mode

To see detailed logs:
1. Go to Actions tab in GitHub
2. Click on a workflow run
3. Expand the "Run visa status check" step
4. Review console output

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## ⚠️ Disclaimer

This tool is for personal use only. By using this automation:
- You are responsible for compliance with the Spanish consular website's terms of service
- The maintainers are not liable for any issues arising from the use of this tool
- Always ensure you have the right to automate access to the website
- Use responsibly and at your own risk

## 📄 License

This project is open source and available under the MIT License.

## 💡 Tips

- **First Time Setup**: Run manually first to ensure everything works
- **Status History**: `visa_status.txt` keeps all historical checks
- **Cost**: GitHub Actions is free for public repos (2,000 minutes/month for private)
- **Pushover**: Free for 30 days, then one-time $5 payment per platform

## 🌟 Acknowledgments

- Spanish Ministry of Foreign Affairs for the consular services
- Pushover for reliable push notifications
- Tesseract OCR project for CAPTCHA recognition

## 📮 Support

For issues or questions:
1. Check the Troubleshooting section
2. Review existing GitHub Issues
3. Create a new issue with details

---

**Good luck with your visa application! 🎉**
