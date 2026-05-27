# S3 Backup Setup & Operation Guide

## Overview

The GoogleCleaners application now includes advanced Google Drive to S3 backup functionality that:
- Scans all Google Drive folders
- Identifies folders larger than 200 MB
- Backs up folders to encrypted S3 storage
- Generates detailed reports

## Prerequisites Setup

### 1. AWS Account & Credentials Setup

#### Step 1: Create AWS Account
- Go to https://aws.amazon.com
- Sign up for an AWS account (free tier available)

#### Step 2: Create S3 Bucket
```bash
# Using AWS CLI (install: pip install awscli)
aws s3 mb s3://cyberpunktokyojapan --region us-east-1
```

Or via AWS Console:
1. Go to S3 service
2. Click "Create bucket"
3. Name: `cyberpunktokyojapan`
4. Region: `us-east-1`
5. Enable encryption (default: AES256)

#### Step 3: Create IAM User for Programmatic Access
1. Go to IAM Console
2. Click "Users" → "Create user"
3. Username: `GoogleCleaners`
4. Enable "Access key - Programmatic access"
5. Attach Policy: `AmazonS3FullAccess`
6. **Save Access Key ID and Secret Access Key**

### 2. Configure AWS Credentials

#### Option A: Environment Variables (Recommended for Security)
```bash
export AWS_ACCESS_KEY_ID="your_access_key"
export AWS_SECRET_ACCESS_KEY="your_secret_key"
export AWS_DEFAULT_REGION="us-east-1"
```

#### Option B: AWS Credentials File
Create `~/.aws/credentials`:
```ini
[default]
aws_access_key_id = YOUR_ACCESS_KEY
aws_secret_access_key = YOUR_SECRET_KEY
```

#### Option C: Config File (app/config.yaml)
```yaml
drive:
  s3_backup_enabled: true
  s3_bucket: "cyberpunktokyojapan"
  s3_region: "us-east-1"
  s3_encryption: "AES256"
  s3_folder_size_threshold_mb: 200
  # Or add credentials directly (NOT RECOMMENDED)
  # aws_access_key: "YOUR_KEY"
  # aws_secret_key: "YOUR_SECRET"
```

### 3. Google Drive API Permissions

The current implementation requires Drive API scope. Existing tokens need to be refreshed:

```bash
# Delete old token files to force re-authentication
rm token_*.pickle

# Run program to re-authenticate with new Drive scopes
python3 -m app.main --drive-only --dry-run
```

## Operation

### 1. Test Mode (Recommended First)
```bash
# Preview what would be backed up
python3 -m app.main --drive-only --dry-run --test-mode
```

### 2. Full Scan & Backup (Dry-Run)
```bash
# Scan all folders without uploading
python3 -m app.main --drive-only --dry-run
```

### 3. Execute Backup (LIVE)
```bash
# Actually upload folders to S3
python3 -m app.main --drive-only
```

### 4. Specific Account
```bash
# Backup specific account only
python3 -m app.main --drive-only --account user@gmail.com
```

## Output & Reports

### Console Output
```
☁️  Starting Google Drive to S3 backup (user@gmail.com)...
✓ Connected to S3 bucket: cyberpunktokyojapan
🔍 Scanning Google Drive for folders > 200 MB...
  Found: Project Files (250.50 MB)
  Found: Video Archive (1250.75 MB)
  Total large folders found: 2

Processing folder: Project Files (250.50 MB)
  ✓ Uploaded: Document1.pdf (2.30 MB)
  ✓ Uploaded: Document2.docx (1.50 MB)
  ✓ Uploaded: Data.xlsx (5.20 MB)
  ...
✓ Successfully backed up: Project Files

S3 BACKUP SUMMARY
============================================================
Account: user@gmail.com
  Folders Processed: 2
  Successful: 2
  Failed: 0
  Total Uploaded: 1501.25 MB
    ✓ Project Files: 127 files
    ✓ Video Archive: 45 files
```

### Report File
Generated as: `s3_backup_report_YYYYMMDD_HHMMSS.json`

Example:
```json
{
  "timestamp": "2026-05-27T13:14:32.123456",
  "accounts_processed": 1,
  "mode": "live",
  "s3_backups": [
    {
      "account": "user@gmail.com",
      "folders_processed": 2,
      "folders_successful": 2,
      "folders_failed": 0,
      "total_uploaded_mb": 1501.25,
      "uploads": [
        {
          "folder_name": "Project Files",
          "folder_id": "1A2b3C4d5E6f7G8h9I0j",
          "success": true,
          "files_uploaded": 127,
          "files_failed": 0,
          "total_bytes": 262144000,
          "s3_path": "s3://cyberpunktokyojapan/Project Files/",
          "errors": []
        }
      ]
    }
  ]
}
```

## Security Features

### Encryption

#### AES256 (Server-Side Encryption)
- Default encryption method
- AWS-managed encryption keys
- No additional configuration needed
- Cost: Minimal

**Configuration:**
```yaml
s3_encryption: "AES256"
```

#### KMS (Key Management Service)
- Customer-managed encryption keys
- More control over key lifecycle
- Higher cost
- Better for sensitive data

**Configuration:**
```yaml
s3_encryption: "aws:kms"
# Then set KMS key in AWS console
```

### Additional Security Measures

1. **Bucket Policy** - Restrict access
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::cyberpunktokyojapan",
        "arn:aws:s3:::cyberpunktokyojapan/*"
      ],
      "Condition": {
        "StringNotLike": {
          "aws:SourceArn": "arn:aws:iam::YOUR_ACCOUNT_ID:user/GoogleCleaners"
        }
      }
    }
  ]
}
```

2. **Versioning** - Keep backup history
```bash
aws s3api put-bucket-versioning \
  --bucket cyberpunktokyojapan \
  --versioning-configuration Status=Enabled
```

3. **Lifecycle Policies** - Archive old backups
```bash
aws s3api put-bucket-lifecycle-configuration \
  --bucket cyberpunktokyojapan \
  --lifecycle-configuration file://lifecycle.json
```

## Configuration Reference

### config.yaml Drive Section
```yaml
drive:
  # Cleanup old files settings
  delete_older_than_days: 365
  archive_folder_name: "Old Archive"
  size_gb_threshold: 1
  
  # S3 backup settings
  s3_backup_enabled: true           # Enable/disable backups
  s3_bucket: "cyberpunktokyojapan"  # S3 bucket name
  s3_region: "us-east-1"            # AWS region
  s3_encryption: "AES256"           # AES256 or aws:kms
  s3_folder_size_threshold_mb: 200  # Minimum folder size to backup
  
  # AWS Credentials (optional - use env vars instead)
  # aws_access_key: ""
  # aws_secret_key: ""
```

## Troubleshooting

### Issue: "Unable to locate credentials"
**Solution:**
```bash
# Set environment variables
export AWS_ACCESS_KEY_ID="your_key"
export AWS_SECRET_ACCESS_KEY="your_secret"
export AWS_DEFAULT_REGION="us-east-1"

# Verify
aws sts get-caller-identity
```

### Issue: "NoSuchBucket"
**Solution:**
```bash
# Verify bucket exists
aws s3 ls

# Or create it
aws s3 mb s3://cyberpunktokyojapan --region us-east-1
```

### Issue: "Access Denied" from S3
**Solution:**
- Check IAM user has S3 permissions
- Verify bucket policy allows access
- Check region matches config

### Issue: "Insufficient Permissions" for Drive
**Solution:**
```bash
# Delete old tokens to force re-authentication
rm token_*.pickle

# Run again - will ask for permission to access Drive
python3 -m app.main --drive-only --dry-run
```

### Issue: Backup Slow
**Solutions:**
- Run during off-peak hours
- Check network speed
- Consider breaking into smaller batches
- Use limit parameter: `--test-mode` (5 items)

## Cost Estimation

### AWS Pricing (May 2026)
- **S3 Storage:** $0.023 per GB/month
- **Data Transfer Out:** $0.09 per GB
- **Data Transfer In:** Free
- **Requests:** $0.0004 per 1,000 PUT requests

### Example: 1TB Backup
- **Monthly Storage:** $23 (1000 GB × $0.023)
- **Initial Upload:** $0.09 (assuming no data out)
- **Total First Month:** ~$23.09

## Best Practices

1. **Regular Backups**
   - Schedule weekly/monthly runs
   - Use cron job or task scheduler

2. **Monitoring**
   - Check report files regularly
   - Set up email alerts for failures
   - Monitor S3 billing

3. **Testing**
   - Always run with `--dry-run` first
   - Test restoration process monthly
   - Verify backups in S3 console

4. **Security**
   - Rotate AWS credentials every 90 days
   - Use IAM roles in production
   - Enable MFA on AWS account
   - Keep credentials in environment, not in code

5. **Documentation**
   - Keep backup inventory
   - Document folder structures
   - Note important backup dates

## Cron Job Example

```bash
# Backup every Sunday at 2 AM
0 2 * * 0 cd /home/elias/PycharmProjects/GoogleCleaners && \
  python3 -m app.main --drive-only >> /var/log/google-cleaners-backup.log 2>&1
```

## Support & Additional Resources

- AWS Documentation: https://docs.aws.amazon.com/s3/
- Google Drive API: https://developers.google.com/drive
- Boto3 Documentation: https://boto3.amazonaws.com/v1/documentation/api/latest/index.html

---

**Version:** 1.0  
**Date:** May 27, 2026  
**Status:** Production Ready
