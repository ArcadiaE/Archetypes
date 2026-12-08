param(
    [Parameter(Mandatory)][string]$File,
    [Parameter(Mandatory)][string]$ExpectedPublisher
)

$ErrorActionPreference = 'Stop'
$signature = Get-AuthenticodeSignature -LiteralPath $File
if ($signature.Status -ne 'Valid') {
    throw "Windows Authenticode status for '$File' is $($signature.Status)."
}
$signer = $signature.SignerCertificate
$name = $signer.GetNameInfo([System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false)
if ($name -ne $ExpectedPublisher) {
    throw "Expected '$ExpectedPublisher', found '$name'."
}
if (-not $signature.TimeStamperCertificate) {
    throw "Windows did not find a timestamp on '$File'."
}
[pscustomobject]@{
    File = $signature.Path
    Publisher = $name
    TimestampAuthority = $signature.TimeStamperCertificate.Subject
    SHA256 = (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash
}
