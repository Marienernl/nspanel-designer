# NSPanel Designer v0.3.0-alpha readiness

Status: alpha software for testing. Publication status is recorded in GitHub Releases; physical validation is not completed.

The designer version labels the local tool and its documentation. The upstream
Homey app ID, version (1.0.0 at the reviewed commit), author and firmware
remain unchanged. The fork uses the same Homey app identity, so do not assume
side-by-side installation with the upstream app or automatic recovery of its
previous version. Back up the existing configuration and installed TFT
before installing this fork. This release concerns the local Studio, not Homey App Store publication.

## Architecture comparison

GitHub compare from upstream TimBroddin/be.titansofindustry.nspanel at
a47e6ca0bce9a061562b24a1f9f1a01fe28d5c76 to the merged PR #13 at
e7276395cf24c2ee1ca39175a97954103223f7ba: 211 commits ahead, 0 behind,
71 changed files, 6101 insertions and 85 deletions. This is the snapshot
before the quality-review fixes, not a count for the final candidate.

28 changed files are in designer/, 12 in docs/, 7 in workflows, and 6
in tests/. The rest include Homey settings and runtime extensions. The
original firmware/, tft/, design/, transport, upload helper and app identity
are unchanged. The new alpha architecture workflow protects these paths
against accidental modifications relative to the pinned upstream commit.
Intentional future changes require a reviewed revision of this boundary.

The Homey app still drives the panel through Tim's ESPHome native API.
No new communication stack, polling loop or automation engine is introduced.
The local artwork bridge reuses the original renderPage/layout. The data-only
manifest validator is shared by the designer, settings, preflight and runtime.
The original dashboard and the standalone native editor remain available.
Local designer files and environments are excluded via .homeyignore.

## Review findings and changes

| Finding | Disposition |
| --- | --- |
| Concurrent capability watches could publish stale lookups or callbacks. | Generation and subscription identity checks; deduplicate device lookups per watch pass. |
| Invalid catalog could trigger expensive compilation before target validation. | Validate before compilation, retain verification of completed bundle. |
| Pending forms could be hidden when navigating to another screen. | Block screen navigation until apply or explicit discard. |
| CI paths did not always cover changes to shared manifest, API or compiler inputs. | Expand relevant paths and add upstream-boundary guard. |
| Setup instructions and browser dependency versions diverged. | Central requirements, pinned nxwright commit and browser package matching successful PR #13. |

All findings above concern source/code review and automated regression tests.
No measured real-panel latency or new hardware compatibility claim is made.
Full visual review of the generated Studio screenshot and real Homey webview
remains outstanding. Browser screenshot artifacts use synthetic devices.

## Alpha setup

The Windows setup starter and local configuration assistant are described in [setup-assistant-nl.md](setup-assistant-nl.md). The separate firmware wizard can compile and explicitly initiate installation; no physical test is performed automatically.

Windows: install Git, Python 3.13 (64-bit, matching the CI desktop baseline) and Bun. Newer Python versions may lack wheels for ESPHome dependencies.
From the repository in PowerShell:

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r designer/requirements.txt
    .\.venv\Scripts\python.exe -m playwright install chromium
    .\.venv\Scripts\python.exe designer/server.py --studio

Subsequent starts: designer/start-windows.cmd. For native editing only,
requirements-native.txt is sufficient; artwork and the complete Studio
workflow need Bun and Chromium. The direct desktop dependencies are pinned;
transitive Python packages and Bun are not a fully locked environment.
Homey app installation remains separate. ESPHome is an optional dependency in Windows setup.

## Publication and hardware support gates

For an explicitly marked alpha prerelease, require all final software CI workflows to pass, inspect the source archive and confirm the release commit. The remaining items are required before declaring physical compatibility or stable support:

- [ ] Review actual Studio screenshot and test real Windows launch.
- [ ] Confirm real Homey metadata and file exchange in the Homey interface.
- [ ] Complete physical A/B/C baseline with original and compiled TFT.
- [ ] Complete D/E/F on the actual panel, including rollback and timings.
- [ ] Resolve any blocking findings before declaring hardware support.

See [Studio workflow](studio-workflow-nl.md),
[installation preflight](install-preflight-nl.md) and
[physical test guide](hardware-test-nl.md).
The offline report tool does not verify physical evidence or approve releases.

## Known limitations

Only the original Sonoff NSPanel EU is in scope. Actual Homey Pro, Pro mini,
Self-Hosted and real device metadata are not validated by CI. The room-aware
TFT is optional and requires the matching manifest; arbitrary new pages,
drag sliders, popup pickers and automated flashing are not included.
The simulator uses sample data. The browser compiler and previews are local
and not required when the installed Homey app and panel are operating.
No unattended installation or full backup is provided. Guided firmware and TFT transfers require explicit user confirmation. Live hardware, multicast and real ESPHome compilation have not been verified. First physical alpha test should use one panel; unique per-panel firmware configuration is not automated. Project switching
uses one active workspace per server; don't edit concurrently in old tabs.

## Source publication

The alpha-package workflow builds an archive from the checked-out Git commit, validates required tracked files and rejects known local/private paths. The workflow packages a CI artifact and can publish the exact main commit as a GitHub prerelease. After final CI and merge, verify the release; if the merge does not trigger publication, run Alpha source package on main with publish_alpha enabled. Do not overwrite an existing tag or release. The experimental additional-slot generator is excluded from this feature freeze. The source commit and SHA256 accompany the CI artifact. See [quickstart](quickstart-nl.md) and [release notes](release-notes-alpha.md).
