# GitHub & GitHub Actions Commands (NewsAlerts)

Reference commands for `fix-ci` using the signed-in `gh` CLI from inside a NewsAlerts repository or worktree.

## Waiting for Workflows

### PR Branch Pipeline
```powershell
.venv\Scripts\python.exe .agents/skills/fix-ci/scripts/wait_for_ci.py `
  --timeout 900 --settle 45 `
  --require "Multi-OS CI & Execution Validation" `
  --require "PR Validation Bot" `
  --require "Secret Scanning & Leak Detection"
```

### Post-Merge `main` Release & Packaging Pipeline
```powershell
$sha = (git rev-parse origin/main).Trim()
.venv\Scripts\python.exe .agents/skills/fix-ci/scripts/wait_for_ci.py `
  --sha $sha --timeout 900 --settle 45 `
  --require "Multi-OS CI & Execution Validation" `
  --require "Release Automation & Multi-OS Packaging" `
  --require "Secret Scanning & Leak Detection"
```

## Inspecting Runs, Logs & Checks

```powershell
# List all workflow runs for a commit
gh run list --commit $sha --json databaseId,workflowName,status,conclusion,attempt,url

# Inspect failed job logs
gh run view <run-id> --log-failed

# Rerun only failed jobs (transient infrastructure flake)
gh run rerun <run-id> --failed

# Confirm PR checks summary
gh pr checks <pr-number>
```

## Reading & Resolving PR Review Threads

```powershell
# List inline review threads with resolution state
gh api graphql -F owner=mlgitdev -F repo=NewsAlerts -F n=<pr-number> -f query='
  query($owner:String!, $repo:String!, $n:Int!) {
    repository(owner:$owner, name:$repo) { pullRequest(number:$n) {
      reviewThreads(first:100) { nodes {
        id isResolved isOutdated path line
        comments(first:50) { nodes { databaseId author { login } body url createdAt } }
      } }
    } }
  }'

# Reply to an inline thread (using the first comment's databaseId)
gh api "repos/mlgitdev/NewsAlerts/pulls/<pr-number>/comments/<comment-id>/replies" -f body="Fixed in <sha>: ..."

# Resolve an addressed thread
gh api graphql -F id=<thread-id> -f query='
  mutation($id:ID!) { resolveReviewThread(input:{threadId:$id}) { thread { isResolved } } }'
```
