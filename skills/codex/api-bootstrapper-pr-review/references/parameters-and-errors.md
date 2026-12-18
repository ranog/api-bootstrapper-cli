# Parameters and Errors

## Inputs

- Current repository and branch, or a PR number supplied by the user.
- User authorization for GitHub replies. Skill invocation alone does not authorize publication.
- Local Spec Kit artifacts, when present, as private review evidence.

## Access and scope

- No PR on the current branch: report this, do not reply in another PR, and limit work to safely attributable local analysis.
- GitHub access or pagination failure: report which reviews, comments, threads, or checks could not be verified. Do not treat inaccessible data as absent.
- Remote head changes: refresh the head, threads, and matching checks before concluding or publishing a reply.
- Local fixes without push: state that they are local; do not claim the PR contains them.
- Unclear business rule or contract: present the evidence and decision needed, and continue independent findings.
