#requires -Version 5.1
# Read-only. The optional list of db certificate fingerprints is for local use only.
param(
    [ValidatePattern('\A[0-9a-fA-F]{64}\z')]
    [string]$EmpreinteAuthenticode = '5205B7AD84CA2ABEE2FFE007FC68C80E8FC95FA588530A3B03BA2069E1D2380C',
    [switch]$InclureAutoritesLocales
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../../docs/secure-boot-5g/synthese.ps1')

function Read-NovaOemDatabase([byte[]]$Bytes, [string]$Expected, [bool]$ListCertificates) {
    # The shared parser validates every ESL, including the fixed-width SHA256 entries.
    $row = [ordered]@{ empreinte_pe=$false; autorites=(Read-EslSummary $Bytes) }
    $certs = [System.Collections.Generic.SortedSet[string]]::new()
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        for ($i=0; $i -lt $Bytes.Length; $i+=$size) {
            $type = [Guid]::new([byte[]]$Bytes[$i..($i+15)])
            $size = [BitConverter]::ToUInt32($Bytes,$i+16)
            $header = [BitConverter]::ToUInt32($Bytes,$i+20)
            $step = [BitConverter]::ToUInt32($Bytes,$i+24)
            for ($n=$i+28+$header; $n -lt $i+$size; $n+=$step) {
                if ($type -eq [Guid]'c1c41626-504c-4092-aca9-41f936934328') {
                    if ([BitConverter]::ToString($Bytes,$n+16,32).Replace('-','') -eq $Expected) {
                        $row.empreinte_pe=$true
                    }
                } elseif ($ListCertificates -and $type -eq [Guid]'a5c059a1-94e4-4aa7-87b5-ab155c2bf072') {
                    $digest = $sha.ComputeHash($Bytes,$n+16,$step-16)
                    $null = $certs.Add([BitConverter]::ToString($digest).Replace('-',''))
                }
            }
        }
        if ($ListCertificates) { $row['x509_der_sha256_local'] = @($certs) }
        return $row
    } finally { $sha.Dispose() }
}

function Get-NovaOemReport([string]$Expected, [bool]$ListCertificates,
                           [scriptblock]$Confirm, [scriptblock]$ReadVariable, [scriptblock]$ReadProtection) {
    $result = [ordered]@{
        secure_boot='indetermine'; db='indetermine'; dbx='indetermine'; bitlocker='indetermine'
        authenticode_sha256=$Expected.ToUpperInvariant()
        fraicheur_dbx='indetermine'; politique_sbat='indetermine'; admission_oem='non_etablie'
    }
    try {
        $active = & $Confirm
        if ($active -is [bool]) { $result.secure_boot = $active }
    } catch {}
    foreach ($name in 'db','dbx') {
        try {
            $var = & $ReadVariable $name
            $result[$name] = Read-NovaOemDatabase $var.Bytes $Expected ($ListCertificates -and $name -eq 'db')
        } catch {}
    }
    try {
        $etat = & $ReadProtection
        if ($null -ne $etat.ReturnValue -and $etat.ReturnValue -eq 0 -and $null -ne $etat.ProtectionStatus) {
            switch ($etat.ProtectionStatus) {
                0 { $result.bitlocker='inactif' }
                1 { $result.bitlocker='actif' }
            }
        }
    } catch {}
    return $result
}

if ($MyInvocation.InvocationName -ne '.') {
    Get-NovaOemReport $EmpreinteAuthenticode $InclureAutoritesLocales.IsPresent {
        SecureBoot\Confirm-SecureBootUEFI -ErrorAction Stop
    } {
        param($name)
        SecureBoot\Get-SecureBootUEFI -Name $name -ErrorAction Stop
    } {
        $volume = Get-CimInstance -Namespace root/CIMV2/Security/MicrosoftVolumeEncryption -ClassName Win32_EncryptableVolume -Filter ("DriveLetter='{0}'" -f $env:SystemDrive)
        Invoke-CimMethod -InputObject $volume -MethodName GetProtectionStatus
    } | ConvertTo-Json -Depth 4
}
