#requires -Version 5.1
# SPDX-License-Identifier: MIT
# Simulations uniquement, y compris sur Windows. Aucun appel de collecte sur l'hote.
param([string]$SortieFictive)
. (Join-Path $PSScriptRoot 'novaos-inventaire-materiel.ps1')
Initialize-AcpiNative
function Check($condition,$name) {
    if (!$condition) { throw "ECHEC $name" }
    Write-Output "OK $name"
}
function Reject([scriptblock]$fn,$name) {
    $rejected=$false
    try { $null=& $fn } catch { $rejected=$true }
    Check $rejected $name
}
function Make-Table($name,[byte[]]$body) {
    $v=New-Object byte[] (36+$body.Length)
    [Text.Encoding]::ASCII.GetBytes($name).CopyTo($v,0)
    [BitConverter]::GetBytes([uint32]$v.Length).CopyTo($v,4)
    $v[8]=1
    $body.CopyTo($v,36)
    $v[9]=(256-(($v | Measure-Object -Sum).Sum%256))%256
    return ,$v
}
$fixtures=@{
    DMAR=Make-Table DMAR ([byte[]](47,1,0,0,0,0,0,0,0,0,0,0,0,0,16,0,1,0,0,0,0,16,0,0,0,0,0,0))
    MCFG=Make-Table MCFG ([byte[]](0,0,0,0,0,0,0,0,0,0,0,224,0,0,0,0,0,0,0,255,0,0,0,0))
    APIC=Make-Table APIC ([byte[]](0,0,224,254,1,0,0,0,0,8,2,6,1,0,0,0,9,16,0,0,19,0,0,0,1,0,0,0,9,0,0,0))
    HPET=Make-Table HPET ([byte[]](1,0,0,0,0,64,0,0,0,0,208,254,0,0,0,0,0,128,0,0))
}
$script:enumBytes=[Text.Encoding]::ASCII.GetBytes('DMARMCFGAPICHPET')
$script:failure=''
$api={param($e,$table,$ptr,$size)
    if ($script:failure -eq 'enum') { throw 'erreur fictive' }
    $name=[Text.Encoding]::ASCII.GetString([BitConverter]::GetBytes([uint32]$table))
    if ($e) { $data=$script:enumBytes } else { $data=$fixtures[$name] }
    if ($ptr -eq [IntPtr]::Zero) {
        if (!$e -and $script:failure -eq 'size') { return 1048577 }
        return $data.Length
    }
    if (!$e -and $script:failure -eq 'race') { return $size+1 }
    [Runtime.InteropServices.Marshal]::Copy($data,0,$ptr,$data.Length)
    return $data.Length
}
$files=[ordered]@{}
$tables=@(Get-AcpiInventory $api $files)
Check ($tables.Count -eq 4 -and @($tables | Where-Object Etat -ne valide).Count -eq 0) 'quatre tables valides'
Check ($tables[0].Donnees.Entries[0].Base -eq '0x0000000000001000' -and $tables[1].Donnees.Entries[0].Last -eq 255) 'DRHD et ECAM'
Check ($tables[2].Donnees.Entries[0].Id -eq 6 -and $tables[2].Donnees.Entries[1].Id -eq 19) 'APIC local et x2APIC'
Check ($tables[3].Donnees.Bloc -eq '0x00000000FED00000' -and $tables[3].Donnees.TicMinimal -eq 128) 'HPET adresse et tic'
foreach ($name in $fixtures.Keys) {
    Check ([Convert]::ToBase64String($files["ACPI/$name.bin"]) -ceq [Convert]::ToBase64String($fixtures[$name])) "octets $name identiques"
}
$fixtures.DMAR[9]=$fixtures.DMAR[9] -bxor 1
$badFiles=[ordered]@{}
$bad=@(Get-AcpiInventory $api $badFiles)
Check ($bad[0].Etat -eq 'invalide' -and !$badFiles.Contains('ACPI/DMAR.bin') -and $bad[1].Etat -eq 'valide') 'checksum faux isole'
$fixtures.DMAR[9]=$fixtures.DMAR[9] -bxor 1
Reject {Decode-Acpi MCFG $fixtures.APIC} 'signature incorrecte'
Reject {Decode-Acpi HPET $fixtures.HPET[0..53]} 'longueur declaree incorrecte'
Reject {Decode-Acpi HPET (Make-Table HPET (New-Object byte[] 20))} 'adresse HPET nulle'
Reject {Decode-Acpi APIC (Make-Table APIC (New-Object byte[] 10))} 'enregistrement MADT de taille nulle'
Reject {Decode-Acpi MCFG (Make-Table MCFG ($fixtures.MCFG[36..59]+$fixtures.MCFG[44..59]))} 'fenetres MCFG superposees'
Reject {Decode-Acpi DMAR (Make-Table DMAR ($fixtures.DMAR[36..47]+[byte[]](0,0,24,0)))} 'structure DMAR tronquee'
$script:enumBytes=[Text.Encoding]::ASCII.GetBytes('DMARDMARAPIC')
$part=@(Get-AcpiInventory $api ([ordered]@{}))
Check ($part[0].Etat -eq 'ambigu_instances_multiples' -and $part[1].Etat -eq 'absente') 'signatures multiple et absente'
$script:enumBytes=[Text.Encoding]::ASCII.GetBytes('DMARMCFGAPICHPET')
foreach ($script:failure in 'enum','size','race') {
    $f=[ordered]@{}
    $t=@(Get-AcpiInventory $api $f)
    Check ($t.Count -eq 4 -and $f.Count -eq 0 -and $t[0].Etat -like '*indisponible') "echec API $script:failure"
}
$script:failure=''

$rawCores=New-Object byte[] 64
$rawCores[4]=64; $rawCores[8]=1; $rawCores[9]=3; $rawCores[30]=2
$rawCores[32]=5; $rawCores[48]=2; $rawCores[56]=1
$cores=@(Read-CoreTopology $rawCores)
Check ($cores.Count -eq 1 -and $cores[0].SMT -and $cores[0].Groupes[1].Groupe -eq 1 -and $cores[0].Groupes[0].Masque -eq '0x0000000000000005') 'SMT et groupes non contigus'
Reject {Read-CoreTopology $rawCores[0..55]} 'relation CPU tronquee'
$loc=Read-PciLocation 3 0 'PCI segment 8 bus 3, device 0, function 0' @('PCIROOT(0)#PCI(1C00)#PCI(0000)','PRIVE_SENTINELLE')
Check ($loc.Segment -eq 8 -and $loc.Chemins.Count -eq 1) 'segment explicite et chemin filtre'
Check ($null -eq (Read-PciLocation 2 0 'PCI segment 8 bus 3, device 0, function 0' @()).Segment) 'segment contradictoire indetermine'
Check ($null -eq (Read-PciLocation $null 0xFFFFFFFF 'texte inconnu' @()).Device) 'adresse PCI indisponible'
Check ((Read-PciLocation 0 0 'Bus PCI 0, peripherique 0, fonction 0' @()).Segment -eq 0) 'segment simple Windows FR'

function MockNode($id,$class,$cc) {
    $parts=$id -split '\\'
    [pscustomobject]@{PNPDeviceID=$id; PNPClass=$class; HardwareID=@($parts[0]+'\'+$parts[1]); CompatibleID=@($cc); FriendlyName='PRIVE_SENTINELLE'}
}
$rootId='ACPI\PNP0A08\PRIVE_SENTINELLE'
$bridgeId='PCI\VEN_8086&DEV_1234\PRIVE_SENTINELLE'
$wifiId='PCI\VEN_8086&DEV_3165&SUBSYS_00013100&REV_20\PRIVE_SENTINELLE'
$usbId='USB\VID_8087&PID_1234\PRIVE_SENTINELLE'
$btId='USB\VID_8087&PID_1234&MI_00\PRIVE_SENTINELLE'
$nodesFictifs=@(
    MockNode $rootId System ''
    MockNode $bridgeId System 'PCI\CC_060400'
    MockNode $wifiId Net 'PCI\CC_028000'
    MockNode $usbId USB ''
    MockNode $btId Bluetooth 'USB\Class_E0&SubClass_01&Prot_01'
    MockNode 'USB\VID_DEAD&PID_BEEF\PRIVE_SENTINELLE' USB ''
)
function Get-CimInstance {
    param($ClassName,$Filter,$Property,$Namespace)
    if ($ClassName -eq 'MSFT_NetAdapter') { return [pscustomobject]@{PNPDeviceID=$wifiId; NdisPhysicalMedium=9; InterfaceType=71} }
    if ($ClassName -eq 'Win32_PnPEntity') { return $nodesFictifs }
    throw 'Fournisseur simule absent'
}
function Get-PnpDeviceProperty {
    param($InstanceId,$KeyName,$ErrorAction)
    $value=switch ($KeyName) {
        DEVPKEY_Device_Parent {
            if ($InstanceId -eq $wifiId) { $bridgeId }
            elseif ($InstanceId -eq $bridgeId) { $rootId }
            elseif ($InstanceId -eq $btId) { $usbId }
        }
        DEVPKEY_Device_BusNumber { 3 }
        DEVPKEY_Device_Address { 0 }
        DEVPKEY_Device_LocationInfo { 'PCI bus 3, device 0, function 0' }
        DEVPKEY_Device_DriverVersion { '1.2.3' }
    }
    [pscustomobject]@{Data=$value; Type='String'}
}
function Get-CimAssociatedInstance {
    param($InputObject,$Association,$ErrorAction)
    if ($InputObject.PNPDeviceID -eq $bridgeId) { throw 'ressources indisponibles' }
    [pscustomobject]@{CimClass=@{CimClassName='Win32_IRQResource'}; IRQNumber=25}
}
$devices=Get-Devices
$w=$devices.Fonctions | Where-Object Role -eq Wi-Fi
$bt=$devices.Fonctions | Where-Object Role -eq Bluetooth
$bridge=$devices.Fonctions | Where-Object Role -eq Pont_PCI
Check ($devices.Etat -eq 'enumeree' -and $devices.Fonctions.Count -eq 5) 'topologie incluant le parent USB composite'
Check ($w.Parent -eq $bridge.Noeud -and $bt.Parent -and $w.Materiel.SousSystemeConstructeur -eq '3100') 'pont parent et sous-systeme Wi-Fi'
Check ($bridge.Ressources.Etat -eq 'indisponible' -and $w.Ressources.Liste[0].Numero -eq 25) 'ressource absente et IRQ lisible'
Check (($devices | ConvertTo-Json -Depth 12) -notmatch 'PRIVE_SENTINELLE|DEAD|BEEF|FriendlyName') 'serial nom et USB hors perimetre exclus'
foreach ($case in @('020000/Ethernet','0C0330/Controleur_USB','010601/SATA','010802/NVMe','030000/GPU','028000/Reseau_type_indetermine')) {
    $cc,$role=$case.Split('/')
    Check ((Get-Role $nodesFictifs[1] (Get-HardwareFields @() @("PCI\CC_$cc")) $null) -eq $role) "classe $role"
}

function Get-WindowsPlatform {
    [pscustomobject]@{Modele='Modele fictif'; Constructeur='NovaOS'; BIOS='test'; Demarrage='UEFI'; SecureBoot='indisponible'; ProtectionDmaWindows='indisponible'; CoeursActifs=$cores}
}
$members=[ordered]@{}
$date=[datetime]::SpecifyKind([datetime]'2026-01-02T03:04:05',[DateTimeKind]::Utc)
$platform=New-InventoryFiles $members $date $api
$ownFolder=!$SortieFictive
if ($ownFolder) { $SortieFictive=[IO.Directory]::CreateDirectory((Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N')))).FullName }
try {
    $archive=Save-InventoryZip $SortieFictive $platform.Modele $date $members
    Check ([IO.File]::Exists($archive) -and [IO.Path]::GetFileName($archive) -match '^NovaOS-inventaire-Modele-fictif-20260102T030405000Z-') 'ZIP relu nom modele et date UTC'
    Check ([IO.Directory]::GetFiles($SortieFictive).Count -eq 1) 'seule sortie ZIP'
} finally { if ($ownFolder) { [IO.Directory]::Delete($SortieFictive,$true) } }
