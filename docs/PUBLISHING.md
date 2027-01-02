# Publishing and repeatable builds

Use this repository exclusively for the Bulgarian localization and its optional
Cyrillic name-entry keyboard. Do not give write access to shared Mod Manager
contributors unless you also intend to grant them control of this repository's
publishing workflow.

## Prepare a translation release locally

Only the local translation workstation needs the owned supported Steam game.
Rebuild and test the updated translation cache there. Generate a resource
difference ZIP using tools/localization_delta.py (create GAME QA PAYLOAD).
Keep original/translated complete archives, raw extraction databases,
screenshots, private QA evidence and saves outside Git. Never commit game
archives or secrets. Update the release version constants, payload manifest and
payload.sha256 together. Verify the rebuilt output against the actual QA cache
before committing the new payload. Keyboard 0.1.1 checks the compatible font rather than the exact translation version. Verify it for each new payload.

## GitHub build and release

CI builds all packages and runs the payload self-test with no game installed.
Review changes in develop and merge through a pull request to main.
Only after QA and CI, create a version tag on main matching VERSION. The tag
workflow builds both player archives, verifies the SHA256 inventory and creates
a GitHub release (prerelease for beta tags). It does not overwrite existing
releases.

## First Nexus upload and later updates

Add repository Actions secrets (never in source files):

- NEXUS_API_KEY
- NEXUS_BULGARIAN_LOC_MOD_ID

Set repository variable NEXUS_PAGE_NAME to the exact translation-page title.
If main/keyboard group names differ from the defaults below, set
NEXUS_MAIN_FILE_NAME and NEXUS_KEYBOARD_FILE_NAME.

Defaults:
- DQB2 - Bulgarian Localization (main)
- DQB2 - Bulgarian Cyrillic Keyboard (optional)

Run the Nexus workflow manually in first mode only for the main localization group. If already uploaded via Nexus UI, skip first
mode and verify their permanent file-group IDs. Set NEXUS_BULGARIAN_LOC_FILE_ID and
NEXUS_BULGARIAN_KEYBOARD_FILE_ID only after
verifying the IDs in Nexus file management. An upload response ID may be a
version ID, not a permanent group ID. The workflow verifies the destination
and group before upload. It never changes the original Mod Manager or Life Sim.

For subsequent releases, set repository variable NEXUS_AUTO_PUBLISH to true
only when ready. A published release then updates configured groups and archives the previous version of the updated file group;
missing groups are skipped. Only the main package changes the Nexus mod version.
No secrets are provided to PR builds and no first upload is automatic.

The public repository and GitHub's automatically generated source archives replace the separate developer ZIP.

The optional keyboard is available through GitHub. Automatic Nexus publication always updates only the main localization. The first keyboard version did not pass automated review; a new, genuinely revised keyboard may be submitted for normal review only by explicit manual dispatch in update mode to its existing verified file group. Do not bypass scanning, create duplicate groups or retry a rejected submission. The keyboard has its own version and never changes the translation page version.

Before switching packaging technologies, evaluate Briefcase separately and verify the installer and keyboard runtime on Windows; the first beta stays on its already tested PyInstaller build.
