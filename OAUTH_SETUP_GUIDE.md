# Google OAuth Setup Guide

## Problem: "Authorization Error" or "Access Blocked"

Your GoogleCleaners app is in **testing mode**, which restricts who can authorize it. This guide shows how to fix it.

## Solution Options

### Option 1: Add Test Users (Fastest - 5 minutes)

This allows you to test the app while in testing mode.

#### Steps:

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com
   - Select project: `my-project-44967-476718`

2. **Go to OAuth Consent Screen**
   - Left menu → APIs & Services → OAuth consent screen
   - Click "Manage test users"

3. **Add Your Email as Test User**
   - Click "Add Users"
   - Enter your email: `icanworkconstruction@gmail.com`
   - Click "Add"
   - Repeat for other accounts you want to use

4. **Re-run the Program**
   ```bash
   cd /home/elias/PycharmProjects/GoogleCleaners
   rm token_*.pickle  # Clear old tokens
   python3 -m app.main --drive-only
   ```

5. **When prompted:**
   - Visit the authorization URL
   - You should now be able to authorize (no "Access blocked" error)
   - Grant permissions to Gmail and Drive

---

### Option 2: Publish the App (Recommended for Production - 30 minutes)

This moves the app out of testing mode.

#### Steps:

1. **Go to Google Cloud Console**
   - https://console.cloud.google.com
   - Select project: `my-project-44967-476718`

2. **Complete OAuth Consent Screen**
   - Left menu → APIs & Services → OAuth consent screen
   - Make sure you're on the "Edit app registration" page
   - Fill in required fields:
     - **App name:** GoogleCleaners
     - **User support email:** Your email
     - **Developer contact info:** Your email
   - Click "Save and Continue"

3. **Add Scopes**
   - Click "Add or Remove Scopes"
   - Search for and select:
     - `https://www.googleapis.com/auth/gmail.modify`
     - `https://www.googleapis.com/auth/drive.modify`
   - Click "Update"
   - Click "Save and Continue"

4. **Submit for Verification**
   - Scroll to bottom
   - Click "Publish App"
   - Confirm "Make Public"
   - App moves from Testing → Production

5. **Now Any Google Account Can Authorize**
   - Run the program
   - Visit authorization URL
   - Authorize with any Gmail account

---

### Option 3: Use Service Account (For Automation - Advanced)

If you want the program to run without user authorization (headless/cron):

#### Steps:

1. **Create Service Account**
   - Go to: https://console.cloud.google.com/iam-admin/serviceaccounts
   - Click "Create Service Account"
   - Name: `GoogleCleaners`
   - Click "Create and Continue"

2. **Grant Permissions**
   - Add these roles:
     - Editor (for Drive access)
     - Gmail API (for Gmail access)
   - Click "Continue"

3. **Create Key**
   - Click on the service account
   - Go to "Keys" tab
   - Click "Add Key" → "Create new key"
   - Choose "JSON"
   - Download and save as `service-account-key.json`

4. **Update Code to Use Service Account**
   - Update `app/auth.py` to use service account credentials
   - (Contact support for implementation details)

---

## Current Status

Your app is configured with:
- ✅ S3 Bucket: `cyberpunktokyojapan` (connected and working)
- ✅ AWS Encryption: AES256
- ✅ Gmail & Drive scopes: Configured
- ❌ OAuth Status: Testing mode (needs test users or publication)

## Next Steps

1. **Quick Test (Option 1)**: Add yourself as a test user (5 min)
2. **Run the program** once authorized
3. **Verify S3**: Check your bucket at https://s3.console.aws.amazon.com

## Troubleshooting

### "Authorization error" even after adding test user
- Clear cache: `rm token_*.pickle`
- Ensure you're using the correct Google account email
- Check that the test user email matches your authorization attempt

### "Invalid redirect URI"
- Ensure `credentials.json` redirect_uri is: `http://localhost:8080/`
- If modified, update in Google Cloud Console:
  - APIs & Services → Credentials
  - Edit your OAuth 2.0 Client ID
  - Add: `http://localhost:8080/`
  - Save

### Authorization URL shows but doesn't work
- Ensure your Google account is a test user (Option 1)
- Or publish the app (Option 2)
- Or use service account (Option 3)

## Support

For help with Google Cloud Console:
- https://support.google.com/cloud/
- https://developers.google.com/identity

For help with this app:
- Check [README.md](README.md)
- Check [S3_BACKUP_SETUP_GUIDE.md](S3_BACKUP_SETUP_GUIDE.md)

---

**Once authorized, your GoogleCleaners app will:**
1. ✅ Scan Google Drive for folders > 200 MB
2. ✅ Back them up to S3 (encrypted with AES256)
3. ✅ Delete folders > 500 MB after successful backup
4. ✅ Generate detailed reports

**Happy backing up!** 🚀
