# Windows release signing

Archetypes v0.4.0 is an unsigned Windows x64 preview. Its SHA256SUMS.txt identifies the installer bytes. Windows has no publisher signature to validate for that release.

## Eligibility for free signing

Review date 2026-12-09. SignPath Foundation lets approved open-source projects sign Windows releases under the Foundation’s publisher identity. The Foundation assesses each application. Its service retains the signing key. [Program terms](https://signpath.org/terms) · [Application](https://signpath.org/apply)

| Item | Evidence for Archetypes | What remains |
| --- | --- | --- |
| Source and project license | GitHub lists the repository as public. The application code has no project license. The GPL and LGPL texts in the package accompany third-party libraries. | The owner must select an OSI-approved license for the project’s own code. |
| Windows release and user documentation | The project provides a graphical EXE installer, screenshots and a bilingual walkthrough. The v0.4.0 preview and its source are available on GitHub. | Include the tagged revision and its matching release page in the application. |
| Third-party code | The package includes Qt, Python and native libraries. Ollama and model weights are fetched separately. | Resolve the items in the [distribution review](distribution.md). Check which bundled runtimes qualify for the program’s system library exception. |
| Build provenance | `packaging/VERSION` supplies the version for both project executables. A Windows Actions workflow builds tagged commits and verifies artifact hashes and versions. | Confirm a successful Actions run for the release tag and use its run as build evidence. Preserve upstream library signatures. The workflow does not install the app, run models or sign artifacts. |
| Maintainer roles and project reputation | The project has a Windows preview. No signing policy identifies approvers. Repository history alone cannot confirm multifactor authentication or independent use. | Identify the maintainers and release approvers. Document MFA, review procedures and user adoption. SignPath decides whether the evidence is sufficient. |
| User data and network use | The app queries Hugging Face for catalog results. The managed runtime downloads from GitHub. Chat requests go to local Ollama. | Document automatic catalog searches, file downloads and local chat storage in the project privacy policy. Link the signing policy on the homepage and release page when the program arrangement is confirmed. |

## After acceptance

Use the Foundation-approved build integration. For this installer, the desktop executable must be signed before generating its installed-file manifest. Build the MSI with that payload. The setup executable embeds the MSI. If signing the MSI, complete that step before compiling setup. Sign the final setup executable before publishing its SHA-256 checksum. A release approver authorizes the signing request in SignPath.

Verify the final downloaded installer on a Windows machine that uses the standard trust configuration. In Explorer, open the file properties and inspect the signer under Digital Signatures. Open Details to see the Windows verification result. Use the publisher name confirmed by the approved signing policy.

The following check reads the Windows signature, checks the publisher name and requires a timestamp. It also prints the SHA-256 digest for comparison with the release checksum.

~~~powershell
.\tools\verify_signature.ps1 -File $downloadedInstaller -ExpectedPublisher $approvedPublisher
~~~

The current v0.4.0 installer returns NotSigned. No Foundation signing application has been submitted as part of this review.
