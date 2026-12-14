---
name: github-repo-filtering
description: Filter, secure, organize and publish GitHub repositories/profile honestly. Use for public/private decisions, secret exposure, README/Pages/topics/links, code quality and beginner AI-assisted portfolio work.
---

# GitHub Repo Filtering

## Non-negotiables
- Never print, copy, commit or report secret values. Report only file/type/location and rotation need.
- A secret ever in a public repo/history is compromised: make private to limit exposure, revoke/rotate first, then remove/history-rewrite only with owner decision. Deleting in a new commit is not remediation.
- No destructive automation: no delete, visibility change, history rewrite, force-push, collaborator removal or Pages publish without explicit owner approval for that repo/action.
- Honest beginner positioning: say beginner/AI-assisted, list only tools actually used, distinguish learning/planned/working/deployed. Never claim expert, production, users, stars or results without evidence.

## Classify every repo
1. **Private by default:** business operations, customer/supplier/cost/payment data, credentials/config, databases/backups, unfinished sensitive code, personal notes.
2. **Public candidate:** intentional showcase/learning/open source, no private data in current tree or history, license chosen, README accurate.
3. **Archive/unpin candidate:** empty scaffold, duplicate, tutorial clone, assignment clutter. Recommend; do not archive/delete automatically.
4. Record: visibility, purpose, audience, data risk, code state, demo/Pages, license, next action.

## Security checklist
- Enable where available: secret scanning, push protection, Dependabot alerts/security updates, code scanning/CodeQL for supported code, private vulnerability reporting/SECURITY.md.
- `.gitignore`: `.env*` except `.env.example` with placeholders, keys/certs, sessions, DBs, backups, logs, build/cache, customer exports. `.gitignore` does not untrack already-committed files.
- Scan current tree + full history with a maintained scanner (e.g. Gitleaks CLI, MIT; note its GitHub Action has separate licensing). Redact findings.
- Branch rules for important repos: protect default branch, block force-push/deletion, require PR/status checks proportionate to solo beginner workflow; do not lock owner out.
- Actions: least-privilege `permissions`, pin third-party actions to full SHA for sensitive workflows, no `pull_request_target` with untrusted checkout, secrets only in GitHub secret store, fork PRs get no secrets.
- Collaborators/apps/deploy keys/PATs: least privilege, remove stale access only with owner approval, prefer fine-grained/short-lived credentials.
- Dependencies: lockfiles, Dependabot grouping to reduce noise, review updates; do not auto-merge major/security changes blindly.

## Public presentation checklist
- Name/description/topics/website accurate; one clear audience and purpose.
- README: what/why, status (learning/planned/working), screenshot/demo if real, stack, tested setup/run, env variable names only, tests, limitations, what was learned, license, contact/link.
- Links: verify every public/demo/Pages/badge/link target; no private Drive/admin/localhost links; Pages only from intended branch/folder and verify rendered site + 404s.
- Profile README: identity, current focus, 3-5 actually-used tools, 3-6 pinned strongest repos with one-line proof, one deliberate outbound link. Avoid badge/stat clutter and fake activity.
- Pin quality over quantity; empty/planned repos must be labelled planned, not presented as finished products.
- Code quality: reproducible install, tests/lint where proportionate, meaningful commits, no generated junk/build artifacts, remove dead files only after owner approval.

## Workflow
1. Inventory read-only; classify risk before cosmetics.
2. Critical secret exposure first: contain + rotate; cosmetics later.
3. Propose per-repo table: keep public / make private / improve / archive-unpin, with reason and exact change.
4. Apply only approved/safe reversible fixes; verify public page, links, Pages and security settings after.
5. Report changed vs verified vs still unknown; never expose secret values.

## Sources downloaded/inspected 2026-12-14
- `~/workspace/tools/github-filtering/sources/awesome-github-profile-readme` — CC0-1.0, commit a2f2de4. Inspiration only; verify each linked example/license before reuse.
- `~/workspace/tools/github-filtering/sources/awesome-README-templates` — MIT, commit d7a8e5c.
- Official GitHub Docs: security features, security/analysis settings, push protection.
- Gitleaks upstream is MIT; not installed here because binary provenance/checksum pinning was not completed in this pass. Do not use its Action without checking current license terms.
- YouTube leads identified: Keith Galli GitHub employer tips and Magdeline Huang profile README basic-to-pro; use for presentation ideas only, official docs win on security/settings.


## Deep filtering pass (added 2026-12-14)

### 1. Account-level gate before repo cosmetics
- Verify passkey/2FA, recovery codes stored offline, verified emails, active sessions, SSH/GPG keys, fine-grained PAT expiry/scope, classic PATs, OAuth apps, GitHub Apps/installations, deploy keys, webhooks and security log (90-day window). Revoke unknown/stale access only with owner approval; never print token values.
- Default new-repo visibility should be private for business/learning experiments until intentionally published. Review profile public email, organization memberships, private-contribution display, sponsors/social links and Copilot/AI training/privacy settings deliberately.
- Commit identity check: author email should map to the intended GitHub account; do not expose a private email in commits if email privacy is desired. Changing old commit emails is history rewrite and needs explicit approval.

### 2. Full-surface inventory (not only files at HEAD)
Check every place data can leak or mislead: current tree, all branches/tags, full history, forks/clones, releases/assets, Actions logs/artifacts/caches, packages/containers, Pages output, wiki, issues/PRs/discussions, gists, commit messages, screenshots, notebooks/output cells, PDFs/docs metadata, test fixtures, seed/demo data, source maps, binaries, archives and generated files.
- Search filenames and content classes: `.env*`, keys/certs, sessions/cookies, DB/backups, exports, invoices, customer/supplier lists, phone/email/address patterns, payment identifiers, internal URLs, localhost/admin links and TODO credentials. Redact values in reports.
- Treat placeholders separately from live secrets: verify shape/provider only, without using/testing the credential. Placeholder config still should be removed from public repos and replaced with `.env.example`.
- Scanner choice: GitHub secret scanning + push protection first for public repos. Gitleaks CLI (MIT) for local/history scans; its Action has separate licensing. TruffleHog open-source edition is AGPL-3.0 and may verify credentials against providers, so use only with explicit approval and controlled egress; never send unknown secrets to a provider casually. Pin scanner version/checksum or action SHA.

### 3. Public-release gate (all must pass)
1. Purpose/audience/status are truthful; beginner/AI-assisted role disclosed where relevant.
2. No private/business/customer/supplier/cost/payment/personal data in any surface above.
3. Full-history secret/PII scan completed or explicitly marked not verified; live secrets rotated before any history cleanup.
4. License/ownership clear; third-party code/assets/images/fonts/datasets have compatible licenses and attribution. No license means others generally have no reuse permission—do not call it open source.
5. README setup tested from a clean clone; demo/Pages/links verified; screenshots contain no private data.
6. Security baseline enabled where plan allows; SECURITY.md/private vulnerability reporting for maintained public code.
7. Owner explicitly approves visibility change. Making private reduces future exposure but does not undo clones, forks, caches or prior access.

### 4. Actions and supply-chain checklist
- Top-level `permissions: contents: read` by default; grant write only to the job/step that needs it. Pages deploy jobs may need `pages: write` + `id-token: write`, isolated from build/test jobs.
- Pin third-party actions and reusable workflows to full commit SHAs for sensitive workflows; review Dependabot action updates before merge.
- Avoid `pull_request_target`/`workflow_run` checking out or executing untrusted PR code with secrets/write token. Treat issue/PR/comment/branch/title/body contexts as untrusted; pass through environment variables, never interpolate directly into shell.
- Secrets: GitHub secret store/environment secrets only, minimally scoped, rotated, never structured JSON blobs, never echoed; remember users with write access can access repo secrets indirectly. Prefer OIDC/short-lived credentials over long-lived cloud keys.
- Dependency hygiene: lockfiles committed where appropriate, Dependabot alerts/security updates, dependency review for PRs, CodeQL/code scanning for supported languages, OpenSSF Scorecard as a heuristic—not certification. Prioritize Dangerous-Workflow, Token-Permissions, Branch-Protection, Pinned-Dependencies, Security-Policy and License findings.
- Releases: sign/checksum artifacts when users download them; do not commit generated binaries unless there is a documented reason.

### 5. Branch/ruleset proportionality for a solo beginner
- Minimum: block force-push and deletion of default branch.
- Add when code matters: require PR, required status checks/tests, dismiss stale approvals, require conversation resolution, block bypass where feasible.
- Do not impose two-reviewer/code-owner rules that lock out a solo owner or encourage fake accounts. Document exceptions instead of silently bypassing.

### 6. Portfolio filtering rubric
Score each public repo 0–2 for: clarity, working proof/demo, README/setup, code/tests, honest status/AI disclosure, maintenance, license/security, visual evidence. Pin only the strongest 3–6; fewer excellent repos beat six uneven ones.
- Keep public: finished or clearly-labelled learning work with proof.
- Improve then pin: real work but weak README/demo/tests.
- Unpin: planned/empty/tutorial clone/duplicate; label planned honestly.
- Private/archive candidate: sensitive, abandoned clutter, assignment dump, untouched fork. Recommend only; owner decides.
- Profile README: identity in first lines, current learning/building, 3–5 real tools, links to best proof, one contact/outbound link. No fake activity, contribution farming, badge/stat walls, visitor counters or copied claims.

### 7. Incident response order
Contain (private/restrict access if approved) → revoke/rotate live secret at provider → check provider/GitHub logs for misuse → remove from current tree → decide history rewrite/fork/cache cleanup → add prevention (push protection, scanner, gitignore, example file) → verify and report what remains unknown. Never test a leaked key to see whether it works unless Ali explicitly approves a safe provider-side check.

### 8. Review cadence
- Monthly: sessions/apps/tokens/keys, Dependabot/secret/code-scanning alerts, public links/Pages, pinned repos.
- Before every public release/visibility change: full public-release gate.
- Quarterly: archive/unpin clutter, refresh profile README, re-check licenses and AI-training/privacy settings.

## Additional sources checked 2026-12-14
- GitHub Docs, repository best practices: https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories
- GitHub Docs, security features: https://docs.github.com/code-security/getting-started/github-security-features
- GitHub Docs, preventing unauthorized access: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/preventing-unauthorized-access
- GitHub Docs, security log: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/reviewing-your-security-log
- GitHub Docs, Pages custom workflows: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- OpenSSF Scorecard concepts via Socket glossary (heuristic checks; official docs/settings win): https://socket.dev/glossary/openssf-scorecard
- Secret-scanner comparison, licenses checked in summary: Gitleaks MIT, TruffleHog AGPL-3.0; no scanner installed in this pass: https://www.secretpigeon.com/blog/gitleaks-vs-trufflehog
- Beginner portfolio presentation ideas only; no text/code copied: https://www.codevra.org/github/github-profile and https://devproof.app/github-developer-profile
