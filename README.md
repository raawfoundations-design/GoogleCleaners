# GoogleCleaners

A comprehensive Gmail and Google Drive cleanup application that helps manage your email inboxes and cloud storage across multiple Google accounts.

## Features

✨ **Gmail Management:**
- 🏷️ **Job Site Organization**: Automatically organizes emails from Indeed, LinkedIn, Glassdoor, Monster, and other job boards into a dedicated "Job Opportunities" folder
- 🗑️ **Auto-delete Old Emails**: Removes emails older than 2 weeks without attachments
- 📎 **Attachment Detection**: Preserves emails with any type of attachment
- 🔄 **Multi-account Support**: Process multiple Gmail accounts in one run
- 🏷️ **Smart Labels**: Creates and manages Gmail labels automatically

💾 **Google Drive Management:**
- Clean up old files from your Drive
- Archive functionality for organized storage

## Installation

### Prerequisites
- Python 3.7+
- Google API credentials (`credentials.json`)

### Setup

1. **Clone the repository:**
```bash
git clone https://github.com/idogitworks/GoogleCleaners.git
cd GoogleCleaners
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up Google API credentials:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project
   - Enable Gmail API and Google Drive API
   - Create OAuth 2.0 credentials (Desktop application)
   - Download credentials as JSON and save as `credentials.json` in the project root

## Configuration

Edit `app/config.yaml` to customize behavior:

```yaml
gmail:
  accounts:
    - "your-email@gmail.com"
    - "another-email@gmail.com"
  
  # Days threshold for old email deletion (default: 14 days)
  old_email_days: 14
  
  # Action for old emails without attachments
  old_email_no_attachment_action: "trash"
  
  # Job sites to organize
  job_sites_folder: "Job Opportunities"
  job_site_senders:
    - "indeed"
    - "linkedin"
    - "glassdoor"
    # ... more job sites
```

## Usage

### Basic Commands

**Test mode (dry-run, limited to 5 items per account):**
```bash
python3 -m app.main --test-mode
```

**Dry-run mode (preview changes without applying):**
```bash
python3 -m app.main --dry-run
```

**Gmail-only cleanup:**
```bash
python3 -m app.main --gmail-only
```

**Drive-only cleanup:**
```bash
python3 -m app.main --drive-only
```

**Clean specific account:**
```bash
python3 -m app.main --account your-email@gmail.com
```

**Full cleanup (applies changes):**
```bash
python3 -m app.main
```

### Help

```bash
python3 -m app.main --help
```

## How It Works

### Email Organization Flow

1. **Job Site Organization** (First Pass)
   - Scans for emails from job sites (Indeed, LinkedIn, Glassdoor, etc.)
   - Automatically creates "Job Opportunities" label if needed
   - Moves all matching emails to this label
   - Preserves emails for future reference

2. **Old Email Cleanup** (Second Pass)
   - Identifies emails older than configured threshold (default: 2 weeks)
   - Checks for attachments
   - **Preserves**: Emails with ANY attachment
   - **Deletes**: Old emails without attachments
   - Takes configured action (trash or permanently delete)

### Multi-Account Processing

The app processes each configured account sequentially:
- Authenticates with each account via OAuth
- Applies the same cleanup rules
- Logs results per account

## Authentication

First run will open a browser window for Google OAuth authentication. Tokens are saved locally as:
- `token_accountname_gmail.com.pickle`

To re-authenticate an account, delete its token file.

## Safety Features

- ✅ **Dry-run mode**: Preview all changes before applying
- ✅ **Test mode**: Limited to 5 items per account for safe testing
- ✅ **Attachment preservation**: Never deletes emails with attachments
- ✅ **Logging**: Detailed logs of all operations
- ✅ **Trash first**: Default action is trash, not permanent delete

## Output Example

```
2026-05-27 11:18:43,058 - INFO - 🧪 TEST MODE: Limited to 5 items

🔍 DRY-RUN MODE: No changes will be applied

============================================================
Processing account: user@gmail.com
============================================================

💼 Organizing job site emails...
  Found 12 emails from job sites
  ✓ Moved email ID 19dcb8b57cf3eba1 to Job Opportunities

🗑️ Scanning for old emails (>14 days) without attachments...
  Found 5 emails older than 14 days
  Processing email 1/5...
  [DRY-RUN] Would trash email ID 19dcb8b57cf3eba1

✅ Gmail cleanup complete
   - Job emails organized: 12
   - Deleted/Trashed: 1
```

## Supported Job Sites

- Indeed
- LinkedIn
- Glassdoor
- Monster
- ZipRecruiter
- Dice
- Built In
- Hired

## Requirements

See `requirements.txt` for dependencies:
- google-api-python-client
- google-auth
- google-auth-httplib2
- google-auth-oauthlib
- PyYAML

## Troubleshooting

### "Request had insufficient authentication scopes"
The account needs Drive access. Delete the token file and re-authenticate, or ensure the OAuth consent screen includes both Gmail and Drive scopes.

### Browser authentication not working
The app falls back to console authentication. Check terminal for the authentication URL.

### No emails found
- Check your account has emails in the configured labels
- Verify date filters in the config
- Ensure no label filters are too restrictive

## Security Considerations

- Token files are stored locally and should not be shared
- Credentials.json contains sensitive OAuth credentials
- .gitignore prevents accidental credential commits
- Always use --dry-run for testing on new accounts

## Roadmap

- [ ] Web UI for easier configuration
- [ ] Scheduled cleanup via cron
- [ ] Email forwarding rules
- [ ] Attachment storage optimization
- [ ] Cloud backup integration

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## Support

For issues and questions, please create an issue on GitHub.

## Author

Created by idogitworks

---

⭐ If this project helped you, please consider giving it a star!
