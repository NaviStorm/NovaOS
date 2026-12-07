#requires -Version 5.1
# SPDX-License-Identifier: MIT
# A lancer par l'operateur apres accord, dans le dossier prive de la collecte ACPI.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Dossier)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess) { throw 'Windows x64 requis' }
$base = [Environment]::GetFolderPath('LocalApplicationData')
$dir = Get-Item -LiteralPath $Dossier
if (-not $dir.PSIsContainer -or $dir.Parent.FullName -ne $base -or
    $dir.Name -notmatch '^NovaOS-ACPI-[a-f0-9]{32}$') { throw 'Dossier prive ACPI attendu' }
for ($d = $dir; $null -ne $d; $d = $d.Parent) {
    if ($d.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Chemin redirige' }
}
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl -LiteralPath $dir.FullName
$rules = @($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
if (-not $acl.AreAccessRulesProtected -or $rules.Count -ne 1 -or
    $rules[0].IdentityReference.Value -ne $sid.Value) { throw 'Dossier non prive' }

function Propriete($id, $nom) {
    try { (Get-PnpDeviceProperty -InstanceId $id -KeyName ("DEVPKEY_Device_"+$nom) -ErrorAction Stop).Data }
    catch { return $null }
}
$debut = [DateTime]::UtcNow
$machines = @(Get-CimInstance -ClassName Win32_ComputerSystem -Property Model)
$bios = @(Get-CimInstance -ClassName Win32_BIOS -Property SMBIOSBIOSVersion)
if ($machines.Count -ne 1 -or $bios.Count -ne 1) { throw 'Origine indeterminee' }
$pci = @(foreach ($p in Get-PnpDevice -PresentOnly) {
    if ($p.InstanceId -notlike 'PCI\*') { continue }
    $id = $p.InstanceId
    $bus = Propriete $id 'BusNumber'
    $address = Propriete $id 'Address'
    if ($null -ne $bus -and ([long]$bus -lt 0 -or [long]$bus -gt 255)) { $bus = $null }
    $slot = $null
    $fn = $null
    if ($null -ne $address -and [long]$address -ge 0 -and [long]$address -le 0x001f0007 -and
        ([long]$address -band 65535) -le 7) {
        $slot = [uint32]$address -shr 16
        $fn = [uint32]$address -band 65535
    }
    [pscustomobject]@{Instance=$id; Parent=Propriete $id 'Parent'; Bus=$bus; Device=$slot;
        Function=$fn; HardwareIds=@(Propriete $id 'HardwareIds'); CompatibleIds=@(Propriete $id 'CompatibleIds');
        LocationPaths=@(Propriete $id 'LocationPaths')}
})
if ($pci.Count -eq 0) { throw 'Aucune fonction PCI presente' }
$tables = @(foreach ($name in 'DMAR.bin','MCFG.bin','APIC.bin') {
    $file = Join-Path $dir.FullName $name
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        if ((Get-Item -LiteralPath $file).Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Table redirigee'
        }
        [pscustomobject]@{Nom=$name; Octets=(Get-Item -LiteralPath $file).Length;
            ModificationUtc=(Get-Item -LiteralPath $file).LastWriteTimeUtc.ToString('o');
            SHA256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash}
    }
})
$report = [ordered]@{Schema=1; DebutUtc=$debut.ToString('o'); FinUtc=[DateTime]::UtcNow.ToString('o'); Modele=$machines[0].Model;
    Firmware=$bios[0].SMBIOSBIOSVersion; Tables=$tables; Fonctions=$pci}
$path = Join-Path $dir.FullName 'topologie-pci-privee.json'
$bytes = [Text.Encoding]::UTF8.GetBytes(($report | ConvertTo-Json -Depth 7))
$file = [IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try { $file.Write($bytes,0,$bytes.Length) } finally { $file.Dispose() }
Write-Output ("Inventaire prive : {0} fonctions PCI" -f $pci.Count)
