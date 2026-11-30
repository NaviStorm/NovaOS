#requires -Version 5.1
# Read-only aggregate for the specific unsigned A8 laboratory PE; no identifiers or recovery keys.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../../docs/secure-boot-5g/synthese.ps1')
function Test-NovaPeHash([byte[]]$Bytes, [string]$Expected) {
    # The shared parser validates every list before membership is examined.
    $null = Read-EslSummary $Bytes
    for ($i=0; $i -lt $Bytes.Length;) {
        $type = [Guid]::new([byte[]]$Bytes[$i..($i+15)])
        $size = [BitConverter]::ToUInt32($Bytes,$i+16)
        $header = [BitConverter]::ToUInt32($Bytes,$i+20)
        $step = [BitConverter]::ToUInt32($Bytes,$i+24)
        if ($type.ToString() -eq 'c1c41626-504c-4092-aca9-41f936934328') {
            for ($n=$i+28+$header; $n -lt $i+$size; $n+=$step) {
                if ([BitConverter]::ToString($Bytes,$n+16,32).Replace('-','') -eq $Expected) {
                    return $true
                }
            }
        }
        $i += $size
    }
    return $false
}
if ($MyInvocation.InvocationName -ne '.') {
    $expected='5205B7AD84CA2ABEE2FFE007FC68C80E8FC95FA588530A3B03BA2069E1D2380C'
    $result=[ordered]@{secure_boot='indetermine'; db='indetermine'; dbx='indetermine'; bitlocker='indetermine'}
    try {$result.secure_boot = SecureBoot\Confirm-SecureBootUEFI -ErrorAction Stop} catch {}
    foreach ($n in 'db','dbx') {
        try {
            $bytes=(SecureBoot\Get-SecureBootUEFI -Name $n -ErrorAction Stop).Bytes
            $result[$n]=[ordered]@{empreinte_pe=(Test-NovaPeHash $bytes $expected); autorites=(Read-EslSummary $bytes)}
        } catch {}
    }
    try {
        $volume = Get-CimInstance -Namespace root/CIMV2/Security/MicrosoftVolumeEncryption -ClassName Win32_EncryptableVolume -Filter ("DriveLetter='{0}'" -f $env:SystemDrive)
        $etat = Invoke-CimMethod -InputObject $volume -MethodName GetProtectionStatus
        if ($etat.ReturnValue -eq 0) {
            $result.bitlocker = @('inactif','actif','indetermine')[[Math]::Min(2,[int]$etat.ProtectionStatus)]
        }
    } catch {}
    $result | ConvertTo-Json -Depth 4
}
