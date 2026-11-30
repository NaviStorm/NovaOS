#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$CertificatsPublics)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'etat-oem.ps1')

function Assert-Oem($Condition, [string]$Name) {
    if (!$Condition) { throw $Name }
    Write-Output "OK $Name"
}
function New-TestList([guid]$Type, [byte[]]$Body) {
    return ,([byte[]]($Type.ToByteArray()+[BitConverter]::GetBytes([int](44+$Body.Length))+
        [BitConverter]::GetBytes([int]0)+[BitConverter]::GetBytes([int](16+$Body.Length))+
        (New-Object byte[] 16)+$Body))
}
$pem = [IO.File]::ReadAllText((Join-Path $CertificatsPublics 'ms-uefi-2023.pem'))
$der = [Convert]::FromBase64String(([regex]::Match($pem,'(?s)-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----').Groups[1].Value))
$x = New-TestList ([guid]'a5c059a1-94e4-4aa7-87b5-ab155c2bf072') $der
$h = New-TestList ([guid]'c1c41626-504c-4092-aca9-41f936934328') (New-Object byte[] 32)
$read = {param($n) if ($n -eq 'db') {@{Bytes=[byte[]]($x+$x)}} else {@{Bytes=$h}}}
$target = '0'*64
$ok = Get-NovaOemReport $target $false {$true} $read {@{ReturnValue=0;ProtectionStatus=1}}
Assert-Oem ($ok.secure_boot -eq $true -and $ok.bitlocker -eq 'actif') 'secure boot et protection active'
Assert-Oem ($ok.db.autorites.ca2023_der -and !$ok.db.autorites.windows2023_der) 'CA applicative 2023'
Assert-Oem (!$ok.db.empreinte_pe -and $ok.dbx.empreinte_pe -and $ok.admission_oem -eq 'non_etablie') 'empreinte interdite independante de la CA'
Assert-Oem (!$ok.db.Contains('x509_der_sha256_local') -and !$ok.dbx.Contains('x509_der_sha256_local')) 'sortie expurgee par defaut'
$local = Get-NovaOemReport ('1'*64) $true {$false} $read {@{ReturnValue=0;ProtectionStatus=0}}
Assert-Oem ($local.secure_boot -eq $false -and $local.bitlocker -eq 'inactif' -and !$local.dbx.empreinte_pe) 'autre PE et protection inactive'
Assert-Oem ($local.db.x509_der_sha256_local.Count -eq 1 -and $local.db.x509_der_sha256_local[0] -eq 'F6124E34125BEE3FE6D79A574EAA7B91C0E7BD9D929C1A321178EFD611DAD901' -and !$local.dbx.Contains('x509_der_sha256_local')) 'inventaire local deduplique limite a db'
foreach ($state in @(@{},@{ReturnValue=0},@{ReturnValue=1;ProtectionStatus=0},@{ReturnValue=0;ProtectionStatus=2},@{ReturnValue=0;ProtectionStatus=9})) {
    $err = Get-NovaOemReport $target $false {throw 'erreur-privee'} {param($n) @{Bytes=[byte[]]($x+0)}} {$state}
    Assert-Oem ($err.secure_boot -eq 'indetermine' -and $err.db -eq 'indetermine' -and $err.dbx -eq 'indetermine' -and $err.bitlocker -eq 'indetermine' -and ($err | ConvertTo-Json -Compress) -notmatch 'erreur-privee') 'erreur ou statut incomplet sans fuite'
}
