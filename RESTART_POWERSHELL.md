# How to Restart PowerShell

## Simple Method

1. **Close the current PowerShell window:**
   - Type: `exit` and press Enter
   - OR click the **X** button in the top-right corner

2. **Open a new PowerShell window:**
   - Press **Windows Key**
   - Type: `powershell`
   - Press **Enter**

3. **Test AWS CLI:**
   ```powershell
   aws --version
   ```

---

## Quick Restart (Same Window)

If you want to restart in the same window:

1. Type: `exit` and press Enter
2. PowerShell will close
3. Open a new PowerShell window from Start Menu

---

## Verify PATH Changes

After restarting, check if AWS CLI is in PATH:

```powershell
# Check if AWS CLI works
aws --version

# Check PATH entries
$env:PATH -split ';' | Select-String -Pattern 'aws|Amazon'
```

You should see `C:\Program Files\Amazon\AWSCLIV2` in the output.

---

## Note

Environment variable changes only take effect in **new** PowerShell sessions. 
You must close and reopen PowerShell for the changes to apply.

