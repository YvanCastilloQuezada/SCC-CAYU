# Delivery Metrics — SCC-CAYU

**Reporting status:** baseline not yet measurable.  
**Source of truth:** GitHub PR/commit/workflow records plus explicitly recorded deployment and incident events.  
**Do not treat a merge as a deployment.**

## Metric definitions

| Metric | SCC-CAYU definition | Required event data | Current status |
|---|---|---|---|
| Change lead time | Time from first commit included in a production deployment to that deployment's successful completion | Commit IDs, deployment ID, deployed SHA, timestamps | NOT_MEASURABLE: no validated deployment event dataset |
| Deployment frequency | Successful production deployments per reporting window | Unique deployment IDs and timestamps | NOT_MEASURABLE |
| Change failure rate | Failed production deployments attributable to a change divided by all production deployments in the same window | Deployment outcomes and linked incident/rollback/hotfix IDs | NOT_MEASURABLE |
| Failed-deployment recovery time | Elapsed time from detected production deployment failure to restored service | Incident/deployment IDs and detection/recovery timestamps | NOT_MEASURABLE |
| MER (internal) | Number of distinct validation rounds a PR required before merge; report median and distribution | PR ID, check-run IDs, head SHAs, round boundaries, merge timestamp | NOT_MEASURABLE until historical event rules are validated |

MER is a project-defined process metric, not a DORA metric. No industry comparison is made. A validation round is one distinct PR head SHA with a completed required-check set; reruns on the same SHA are recorded separately as retries and do not automatically count as another round. Stacked PRs and bot-generated lockfile commits must be identified.

## Reporting rules

- Every report states its UTC window, repository, source event IDs/URLs and calculation version.
- Exclude drafts from merge metrics until ready for review; do not silently omit reverted or hotfixed changes.
- Missing production deployment data yields NOT_MEASURABLE, not a proxy based on Git merges.
- Separate CI duration from lead time and deployment frequency.
- Publish raw event references and calculation output so another reviewer can reproduce the result.
- No targets are set until a reliable baseline exists.

## Initial report

| Metric | Value | Disposition |
|---|---:|---|
| Change lead time | — | NOT_MEASURABLE |
| Deployment frequency | — | NOT_MEASURABLE |
| Change failure rate | — | NOT_MEASURABLE |
| Failed-deployment recovery time | — | NOT_MEASURABLE |
| MER | — | NOT_MEASURABLE |

This report is deliberately empty rather than populated with guessed values. The current GitHub Actions history measures CI validation, not production deployment.
