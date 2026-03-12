# GitHub Setup Guide

## ✅ Local Repository Ready!

Your project has been successfully:
1. ✅ Moved to `~/Projects/mdf-notice-agent`
2. ✅ Git initialized with proper `.gitignore`
3. ✅ Initial commits created (2 commits, 37 files)
4. ✅ Sensitive credentials excluded from git
5. ✅ README.md created for GitHub

---

## 🛑 STOP HERE - Create GitHub Repository

### Step 1: Create GitHub Repository

1. **Go to GitHub** in your browser:
   - https://github.com

2. **Sign in to your GitHub account**

3. **Create a new repository:**
   - Click the **"+"** icon in top-right corner
   - Select **"New repository"**

4. **Configure repository:**
   - **Repository name:** `mdf-notice-agent`
   - **Description:** "Automated troubled loan notice generation system with AI-powered anomaly detection"
   - **Visibility:** Choose **Private** (recommended for business projects)
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
   - Click **"Create repository"**

5. **Copy the repository URL** that appears (looks like):
   ```
   https://github.com/YOUR_USERNAME/mdf-notice-agent.git
   ```

---

## Step 2: Connect Local Repository to GitHub

After creating the GitHub repository, run these commands:

```bash
# Navigate to your project
cd ~/Projects/mdf-notice-agent

# Add GitHub as remote (replace YOUR_USERNAME with your actual GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/mdf-notice-agent.git

# Verify remote was added
git remote -v

# Push to GitHub (first time - sets up tracking)
git push -u origin main
```

**You may be prompted for GitHub credentials:**
- Username: your GitHub username
- Password: use a **Personal Access Token** (not your GitHub password)

### Creating a Personal Access Token (if needed)

1. Go to: https://github.com/settings/tokens
2. Click **"Generate new token"** → **"Generate new token (classic)"**
3. Give it a name: "MDF Notice Agent - Local Dev"
4. Select scopes: ✅ **repo** (all repo permissions)
5. Click **"Generate token"**
6. **Copy the token** (you won't see it again!)
7. Use this token as your password when pushing

---

## Step 3: Verify Upload

After pushing, check GitHub:

1. Go to: `https://github.com/YOUR_USERNAME/mdf-notice-agent`
2. You should see:
   - ✅ 37 files
   - ✅ README.md displayed on homepage
   - ✅ 2 commits
   - ✅ All code files and documentation

3. **Verify sensitive files are NOT there:**
   - ❌ credentials/service-account-key.json (should NOT be visible)
   - ❌ credentials/oauth_credentials.json (should NOT be visible)
   - ❌ credentials/gmail_token.pickle (should NOT be visible)

---

## Future Git Workflow

### Making Changes

```bash
cd ~/Projects/mdf-notice-agent

# Check status
git status

# Add changed files
git add .

# Commit with message
git commit -m "Description of changes"

# Push to GitHub
git push
```

### Pulling Changes (if working from multiple computers)

```bash
cd ~/Projects/mdf-notice-agent
git pull
```

### Viewing History

```bash
# See commit history
git log --oneline

# See what changed in last commit
git show

# See changes not yet committed
git diff
```

---

## Repository Information

**Local Path:** `/Users/seansalas/Projects/mdf-notice-agent`

**Branch:** `main`

**Commits:** 2
1. Initial commit with all project files
2. Added comprehensive README

**Files Committed:** 37

**Files Excluded (in .gitignore):**
- `credentials/service-account-key.json`
- `credentials/oauth_credentials.json`
- `credentials/gmail_token.pickle`
- `*.pyc`, `__pycache__/`
- `.DS_Store`
- `output/notices/`
- `output/pdf/`
- Output CSV files

---

## Troubleshooting

### Issue: "Permission denied (publickey)"

**Solution:** You need to set up SSH keys or use HTTPS with Personal Access Token.

For HTTPS (easier):
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/mdf-notice-agent.git
```

### Issue: "Repository not found"

**Solution:** Make sure:
1. You created the repository on GitHub
2. The repository name matches exactly: `mdf-notice-agent`
3. You're using the correct GitHub username in the URL

### Issue: "Failed to push some refs"

**Solution:** Someone else pushed changes. Pull first:
```bash
git pull origin main --rebase
git push
```

---

## Security Reminders

⚠️ **NEVER commit these files:**
- Service account keys (`.json`)
- OAuth credentials
- API tokens
- Passwords
- Private keys

✅ **Always in `.gitignore`:**
- `credentials/service-account-key.json`
- `credentials/oauth_credentials.json`
- `credentials/gmail_token.pickle`
- Any file with credentials

If you accidentally commit credentials:
1. **Immediately revoke/regenerate** the credentials
2. Remove from git history (complex - may need help)
3. Force push to GitHub

---

## Next Steps After GitHub Setup

1. ✅ Create GitHub repository (in browser)
2. ✅ Connect local repo to GitHub (`git remote add origin`)
3. ✅ Push to GitHub (`git push -u origin main`)
4. ✅ Verify files uploaded correctly
5. ✅ Consider adding collaborators (if needed)
6. ✅ Set up branch protection rules (optional)
7. ✅ Add GitHub Actions for CI/CD (optional)

---

## Useful GitHub Features

### Branch Protection
Protect your `main` branch from accidental changes:
- Settings → Branches → Add rule
- Require pull request reviews
- Require status checks

### Issues
Track bugs and features:
- Issues tab → New issue

### Projects
Organize work:
- Projects tab → New project

### Actions
Automate testing and deployment:
- Actions tab → Set up a workflow

---

## Support

If you have questions about Git or GitHub:
- Git documentation: https://git-scm.com/doc
- GitHub guides: https://guides.github.com
- GitHub help: https://help.github.com

For project-specific questions:
- Contact: sean@nudesk.ai
