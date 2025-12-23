# How to Permanently Add AWS CLI to PATH (Windows)

## Quick Access Methods

### Method 1: Direct Search (Easiest!)
1. Press **Windows Key**
2. Type: `environment variables`
3. Click on **"Edit the system environment variables"**
4. Click **"Environment Variables..."** button
5. In "System variables", select **"Path"** → **"Edit..."**
6. Click **"New"** → Type: `C:\Program Files\Amazon\AWSCLIV2`
7. Click **"OK"** on all dialogs
8. **Restart PowerShell**

---

### Method 2: Direct Command
1. Press **Windows Key + R**
2. Type: `rundll32 sysdm.cpl,EditEnvironmentVariables`
3. Press **Enter**
4. In "System variables", select **"Path"** → **"Edit..."**
5. Click **"New"** → Type: `C:\Program Files\Amazon\AWSCLIV2`
6. Click **"OK"** on all dialogs
7. **Restart PowerShell**

---

### Method 3: Through Settings App
1. Press **Windows Key + I** (opens Settings)
2. Go to **System** → **About**
3. Click **"Advanced system settings"** (on the right)
4. Click **"Environment Variables..."** button
5. In "System variables", select **"Path"** → **"Edit..."**
6. Click **"New"** → Type: `C:\Program Files\Amazon\AWSCLIV2`
7. Click **"OK"** on all dialogs
8. **Restart PowerShell**

---

### Method 4: Using PowerShell (Admin) - Fastest!
1. Right-click **PowerShell** → **"Run as Administrator"**
2. Run this command:
   ```powershell
   [Environment]::SetEnvironmentVariable(
       "Path",
       [Environment]::GetEnvironmentVariable("Path", "Machine") + ";C:\Program Files\Amazon\AWSCLIV2",
       "Machine"
   )
   ```
3. **Restart PowerShell**

---

## Visual Guide

When you open Environment Variables, you'll see:

```
┌─────────────────────────────────────────┐
│  User variables for [YourUsername]     │
│  ┌─────────────────────────────────┐   │
│  │ Variable    │ Value             │   │
│  └─────────────────────────────────┘   │
│                                         │
│  System variables                       │
│  ┌─────────────────────────────────┐   │
│  │ Variable    │ Value             │   │
│  │ Path        │ C:\Windows\...    │   │ ← Select this
│  └─────────────────────────────────┘   │
│                                         │
│  [OK] [Cancel]                         │
└─────────────────────────────────────────┘
```

After clicking "Edit" on Path, you'll see a list. Click "New" and add:
```
C:\Program Files\Amazon\AWSCLIV2
```

---

## Verify It Works

After making changes, **restart PowerShell** and run:

```powershell
aws --version
```

You should see: `aws-cli/2.32.21 ...`

---

## Troubleshooting

**If you can't find Environment Variables:**
- Try Method 1 (Windows Search) - it's the easiest
- Or use Method 4 (PowerShell Admin) - it's the fastest

**If it still doesn't work after restart:**
- Make sure you added it to **System variables** (not User variables)
- Check the path is correct: `C:\Program Files\Amazon\AWSCLIV2`
- Verify the folder exists: `Test-Path "C:\Program Files\Amazon\AWSCLIV2\aws.exe"`
