# Windows release signing

Windows releases currently ship unsigned. Compare the downloaded installer with the release's SHA256SUMS.txt to verify its contents.

## Optional Authenticode signing

For a future signed build, sign the application before generating files.sha256. Package that payload in the MSI. If signing the MSI, sign it before embedding it in setup. Sign the final setup EXE before calculating its release checksum.

To verify a signed installer, check the publisher and timestamp:

~~~powershell
.\tools\verify_signature.ps1 -File $downloadedInstaller -ExpectedPublisher $approvedPublisher
~~~
