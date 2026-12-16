# ScholarSpot – Git Branching and Collaboration Documentation

## 1. Introduction

This document explains the Git branching strategy and collaboration workflow used in the ScholarSpot – AI-Powered Scholarship Recommendation and Verification System.

The project uses Git and GitHub for version control and collaboration between two team members.

The main objective is to maintain organized development, prevent code conflicts, track changes, and ensure that only tested code is merged into the final application.

## 2. Project Team

| Role | Responsibility |
|---|---|
| Project Owner | Repository management and collaboration |
| Team Member / Partner | Application development and code contribution |

Both team members contribute to the same GitHub repository.

## 3. Git Branching Strategy

The project follows a simplified Git Flow branching strategy.

### 3.1 Main Branch

Branch name: `main`

Purpose:
- Stores the stable version of the project.
- Contains tested and approved code.
- Represents the final application version.
- Used for final project demonstrations and releases.

### 3.2 Develop Branch

Branch name: `develop`

Purpose:
- Used for integrating new features.
- Combines frontend and backend development.
- Used for testing integrated modules.
- Acts as the base branch for new feature branches.

### 3.3 Feature Branches

Feature branches are temporary branches created for individual functionalities.

Examples:

- `feature/student-registration-ui`
- `feature/student-registration-api`
- `feature/student-dashboard`
- `feature/scholarship-management`
- `feature/eligibility-analysis`
- `feature/scholarship-recommendation`
- `feature/document-verification`
- `feature/deadline-reminder`

### 3.4 Bugfix Branches

Bugfix branches are created to correct errors in existing functionality.

Examples:

- `bugfix/login-validation`
- `bugfix/database-connection`
- `bugfix/recommendation-error`

## 4. Branch Architecture

The project follows this structure:

```text
ScholarSpot Repository
│
├── main
│
├── develop
│
├── feature/
│   ├── student-registration-ui
│   ├── student-registration-api
│   ├── student-dashboard
│   ├── scholarship-management
│   ├── eligibility-analysis
│   ├── scholarship-recommendation
│   ├── document-verification
│   └── deadline-reminder
│
└── bugfix/
    ├── login-validation
    └── database-connection
```

Note: Feature and bugfix branches are created only when required. They are not all permanent branches.

## 5. Initial Repository Setup

### Step 1: Check Git Status

```bash
git status
```

This command checks the current working tree and identifies uncommitted changes.

### Step 2: Switch to Main

```bash
git switch main
```

### Step 3: Pull Latest Changes

```bash
git pull origin main
```

This downloads and integrates the latest changes from the remote main branch.

### Step 4: Create Develop Branch

```bash
git switch -c develop
```

This creates a new branch named develop and switches to it.

### Step 5: Push Develop Branch

```bash
git push -u origin develop
```

This uploads the develop branch to GitHub and establishes upstream tracking.

### Step 6: Verify Branches

```bash
git branch
```

Expected output:

```text
* develop
  main
```

The asterisk (*) indicates the currently active branch.

## 6. Partner Repository Setup

The project partner must clone the existing repository.

### Step 1: Clone Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Open Project Folder

```bash
cd Scholarship_Recommendation_System
```

### Step 3: Fetch Remote Branches

```bash
git fetch origin
```

### Step 4: Switch to Develop

```bash
git switch --track origin/develop
```

This creates a local develop branch that tracks the remote develop branch.

## 7. Feature Development Workflow

Each team member creates a separate feature branch from the latest develop branch.

Example: Student Registration UI.

### Step 1: Switch to Develop

```bash
git switch develop
```

### Step 2: Pull Latest Changes

```bash
git pull origin develop
```

### Step 3: Create Feature Branch

```bash
git switch -c feature/student-registration-ui
```

### Step 4: Develop the Feature

Implement the required functionality and test the changes.

### Step 5: Stage Changes

```bash
git add .
```

### Step 6: Commit Changes

```bash
git commit -m "feat: add student registration UI"
```

### Step 7: Push Feature Branch

```bash
git push -u origin feature/student-registration-ui
```

## 8. Pull Request Workflow

After completing a feature, the developer creates a Pull Request on GitHub.

Steps:

1. Open the GitHub repository.
2. Navigate to Pull Requests.
3. Select New Pull Request.
4. Set the base branch to `develop`.
5. Select the feature branch as the compare branch.
6. Review the code changes.
7. Resolve any conflicts if required.
8. Merge the approved Pull Request into develop.

Both frontend and backend features are integrated into develop.

## 9. Final Integration Workflow

After completing and testing the integrated application:

1. Verify frontend and backend functionality.
2. Test database connectivity.
3. Perform integration testing.
4. Fix identified bugs.
5. Create a Pull Request from `develop` to `main`.
6. Review the complete changes.
7. Merge approved changes into main.

## 10. Important Git Commands

| Command | Purpose |
|---|---|
| `git status` | Check working tree |
| `git branch` | List local branches |
| `git branch -a` | List local and remote branches |
| `git switch main` | Switch to main |
| `git switch develop` | Switch to develop |
| `git fetch origin` | Fetch remote changes |
| `git pull origin develop` | Update develop |
| `git add .` | Stage changes |
| `git commit -m "message"` | Commit changes |
| `git push origin develop` | Push develop |
| `git merge branch-name` | Merge another branch |

## 11. Best Practices

- Do not directly develop new features in main.
- Always create feature branches from the latest develop.
- Use meaningful branch names.
- Write descriptive commit messages.
- Pull the latest changes before starting development.
- Review code before merging Pull Requests.
- Never upload passwords or secret environment files.
- Test features before merging into develop.
- Merge into main only after successful integration testing.

## 12. Conclusion

The Git branching strategy provides a structured development environment for ScholarSpot.

Using main, develop, feature, and bugfix branches helps both team members collaborate efficiently, maintain code quality, track changes, and develop the application using professional software development practices.