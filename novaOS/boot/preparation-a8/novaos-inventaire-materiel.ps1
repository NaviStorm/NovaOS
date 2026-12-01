#requires -Version 5.1
# SPDX-License-Identifier: MIT
# Inventaire local Windows. Les fonctions ACPI reprennent le collecteur NovaOS 5C.1.
[CmdletBinding()]
param()
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

function Initialize-AcpiNative {
    if ('NovaInventory.Firmware' -as [type]) { return }
    Add-Type -ErrorAction Stop -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
namespace NovaInventory {
    public static class Firmware {
        [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
        public static extern bool GetFirmwareType(out uint kind);
        [DllImport("shell32.dll", ExactSpelling=true)]
        static extern int SHGetKnownFolderPath(ref Guid folder, uint flags, IntPtr token, out IntPtr path);
        public static string Downloads() {
            Guid folder = new Guid("374DE290-123F-4565-9164-39C4925E467B");
            IntPtr path = IntPtr.Zero;
            try {
                Marshal.ThrowExceptionForHR(SHGetKnownFolderPath(ref folder, 0, IntPtr.Zero, out path));
                return Marshal.PtrToStringUni(path);
            } finally { Marshal.FreeCoTaskMem(path); }
        }
        [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
        static extern bool GetLogicalProcessorInformationEx(int kind, IntPtr buffer, ref uint length);
        public static byte[] Cores() {
            uint length = 0;
            GetLogicalProcessorInformationEx(0, IntPtr.Zero, ref length);
            if (Marshal.GetLastWin32Error() != 122 || length == 0 || length > Int32.MaxValue)
                throw new InvalidOperationException();
            IntPtr buffer = Marshal.AllocHGlobal((int)length);
            try {
                uint used = length;
                if (!GetLogicalProcessorInformationEx(0, buffer, ref used) || used > length)
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                byte[] result = new byte[used];
                Marshal.Copy(buffer, result, 0, result.Length);
                return result;
            } finally { Marshal.FreeHGlobal(buffer); }
        }
        const uint Acpi = 0x41435049;
        [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
        static extern uint EnumSystemFirmwareTables(uint provider, IntPtr buffer, uint size);
        [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
        static extern uint GetSystemFirmwareTable(uint provider, uint table, IntPtr buffer, uint size);
        public static uint Read(bool enumerate, uint table, IntPtr buffer, uint size) {
            uint n = enumerate ? EnumSystemFirmwareTables(Acpi, buffer, size)
                               : GetSystemFirmwareTable(Acpi, table, buffer, size);
            if (n == 0) throw new Win32Exception(Marshal.GetLastWin32Error());
            return n;
        }
    }
}
'@
}

function Read-Firmware([scriptblock]$Api, [bool]$Enum, [uint32]$Id) {
    $size = & $Api $Enum $Id ([IntPtr]::Zero) 0
    if ($size -le 0 -or $size -gt 1048576) { throw 'Taille API invalide ou superieure a 1 Mio' }
    $ptr = [Runtime.InteropServices.Marshal]::AllocHGlobal([int]$size)
    try {
        $actual = & $Api $Enum $Id $ptr $size
        if ($actual -ne $size) { throw 'Reponse API incomplete ou taille modifiee' }
        $bytes = New-Object byte[] $size
        [Runtime.InteropServices.Marshal]::Copy($ptr,$bytes,0,$size)
        return ,$bytes
    } finally { [Runtime.InteropServices.Marshal]::FreeHGlobal($ptr) }
}

function U16($b,$i) { [BitConverter]::ToUInt16($b,$i) }
function U32($b,$i) { [BitConverter]::ToUInt32($b,$i) }
function U64($b,$i) { [BitConverter]::ToUInt64($b,$i) }
function Hex64($b,$i) { '0x{0:X16}' -f (U64 $b $i) }

function Read-Scopes($b, [int]$i, [int]$end) {
    while ($i -lt $end) {
        if ($end-$i -lt 6) { throw 'Entete de scope tronquee' }
        $type = $b[$i]
        $len = $b[$i+1]
        if ($len -lt 6 -or $i+$len -gt $end) { throw 'Longueur de scope invalide' }
        $path = @()
        if ($type -in 1,2,3,4,5) {
            if (($len-6)%2 -ne 0 -or ($type -ne 5 -and $len -lt 8)) { throw 'Chemin PCI mal forme' }
            $path = @(for ($j=$i+6; $j -lt $i+$len; $j+=2) {
                if ($b[$j] -gt 31 -or $b[$j+1] -gt 7) { throw 'Couple PCI hors limites' }
                '{0:x2}.{1}' -f $b[$j],$b[$j+1]
            })
        }
        [pscustomobject]@{Type=$type; Bus=$b[$i+5]; Enumeration=$b[$i+4]; Flags=$b[$i+2]; Path=$path}
        $i += $len
    }
}

function Read-Dmar($b) {
    if ($b.Length -lt 48) { throw 'DMAR tronquee' }
    $rows = New-Object 'System.Collections.Generic.List[object]'
    $partial = $false
    for ($i=48; $i -lt $b.Length; $i+=$len) {
        if ($b.Length-$i -lt 4) { throw 'Liste DMAR incomplete ou trop grande' }
        $type = U16 $b $i
        $len = U16 $b ($i+2)
        $head = switch ($type) { 0 {16} 1 {24} 2 {8} default {4} }
        if ($len -lt $head -or $i+$len -gt $b.Length) { throw 'Sous-structure DMAR invalide' }
        $r = [ordered]@{Type=$type; Length=$len}
        if ($type -in 0,1,2) {
            $r.Segment = U16 $b ($i+6)
            $r.All = ($type -ne 1 -and ($b[$i+4] -band 1) -ne 0)
            $r.Scopes = @(Read-Scopes $b ($i+$head) ($i+$len))
            foreach ($scope in $r.Scopes) { if ($scope.Type -notin 1,2,3,4,5) { $partial=$true } }
            if ($type -eq 0) {
                $r.Base = Hex64 $b ($i+8)
                $r.Unit = 'U{0}' -f (1+$rows.Count)
                if ((U64 $b ($i+8)) -eq 0 -or ((U16 $b ($i+8)) -band 4095)) { throw 'Base DRHD invalide' }
            }
            if ($type -eq 1) {
                if (-not $r.Scopes.Count) { throw 'RMRR sans scope' }
                $r.Base = Hex64 $b ($i+8)
                $r.Limit = Hex64 $b ($i+16)
                if ((U64 $b ($i+8)) -gt (U64 $b ($i+16)) -or ((U16 $b ($i+8)) -band 4095) -ne 0 -or
                    ((U16 $b ($i+16)) -band 4095) -ne 4095) { throw 'Intervalle RMRR invalide' }
            }
        } else { $partial = $true }
        $rows.Add([pscustomobject]$r)
    }
    if ($b[36] -gt 63) { throw 'Largeur adresse hote impossible' }
    [pscustomobject]@{AddressBits=1+[int]$b[36]; Flags=$b[37]; Partial=$partial; Entries=$rows.ToArray()}
}

function Read-Mcfg($b) {
    if ($b.Length -lt 60 -or ($b.Length-44)%16 -ne 0) { throw 'Allocations MCFG invalides' }
    $entries = @(for ($i=44; $i -lt $b.Length; $i+=16) {
        $seg = U16 $b ($i+8)
        $first,$last = $b[$i+10],$b[$i+11]
        if ($first -gt $last -or (U64 $b $i) -eq 0 -or ((U32 $b $i) -band 0xfffff)) { throw 'Fenetre ECAM invalide' }
        [pscustomobject]@{Segment=$seg; First=$first; Last=$last; Base=(Hex64 $b $i)}
    })
    $previous=$null
    foreach ($entry in ($entries | Sort-Object Segment,First)) {
        if ($null -ne $previous -and $entry.Segment -eq $previous.Segment -and $entry.First -le $previous.Last) {
            throw 'Fenetres MCFG superposees'
        }
        $previous=$entry
    }
    [pscustomobject]@{Entries=$entries}
}

function Read-Madt($b) {
    if ($b.Length -lt 44) { throw 'MADT tronquee' }
    $partial=$false
    $items = @(for ($i=44; $i -lt $b.Length; $i+=$len) {
        if ($b.Length-$i -lt 2) { throw 'Entete MADT tronquee' }
        $type,$len = $b[$i],$b[$i+1]
        $min = switch ($type) { 0 {8} 1 {12} 2 {10} 4 {6} 5 {12} 9 {16} default {2} }
        if ($len -lt $min -or $i+$len -gt $b.Length) { throw 'Sous-structure MADT invalide' }
        $r = [ordered]@{Type=$type; Length=$len}
        switch ($type) {
            0 { $r.Uid=$b[$i+2]; $r.Id=$b[$i+3]; $r.Flags=U32 $b ($i+4) }
            1 { $r.Id=$b[$i+2]; $r.Address=U32 $b ($i+4); $r.GsiBase=U32 $b ($i+8) }
            2 { $r.Bus=$b[$i+2]; $r.Source=$b[$i+3]; $r.Gsi=U32 $b ($i+4); $r.Flags=U16 $b ($i+8) }
            4 { $r.Uid=$b[$i+2]; $r.Flags=U16 $b ($i+3); $r.Lint=$b[$i+5] }
            5 { $r.Address=Hex64 $b ($i+4) }
            9 { $r.Id=U32 $b ($i+4); $r.Flags=U32 $b ($i+8); $r.Uid=U32 $b ($i+12) }
            default { $partial=$true }
        }
        [pscustomobject]$r
    })
    [pscustomobject]@{Lapic=U32 $b 36; Flags=U32 $b 40; Partial=$partial; Entries=$items}
}

function Decode-Acpi([string]$Name,[byte[]]$Bytes) {
    if ($Bytes.Length -lt 36 -or [Text.Encoding]::ASCII.GetString($Bytes,0,4) -cne $Name -or
        (U32 $Bytes 4) -ne $Bytes.Length) { throw 'Signature ou longueur ACPI invalide' }
    $sum=0
    foreach ($v in $Bytes) { $sum+=[int]$v }
    if ($sum % 256) { throw 'Somme ACPI invalide' }
    switch -CaseSensitive ($Name) {
        DMAR { Read-Dmar $Bytes }
        MCFG { Read-Mcfg $Bytes }
        APIC { Read-Madt $Bytes }
        HPET {
            if ($Bytes.Length -ne 56 -or $Bytes[40] -ne 0 -or (U64 $Bytes 44) -eq 0) {
                throw 'Longueur HPET ou adresse memoire GAS invalide'
            }
            [pscustomobject]@{Bloc=Hex64 $Bytes 44; Identifiant=U32 $Bytes 36; Numero=$Bytes[52];
                TicMinimal=U16 $Bytes 53; LargeurGAS=$Bytes[41]; DecalageGAS=$Bytes[42];
                AccesGAS=$Bytes[43]; Attributs=$Bytes[55]}
        }
        default { throw 'Signature non admise' }
    }
}

function Get-AcpiInventory([scriptblock]$Api, $Files) {
    $counts = @{}
    $enumerated = $false
    try {
        [byte[]]$ids = Read-Firmware $Api $true 0
        if ($ids.Length % 4) { throw 'Enumeration ACPI tronquee' }
        for ($i=0; $i -lt $ids.Length; $i+=4) {
            $id = U32 $ids $i
            $counts[$id] = 1 + [int]$counts[$id]
        }
        $enumerated = $true
    } catch { }
    foreach ($name in 'DMAR','MCFG','APIC','HPET') {
        $id = U32 ([Text.Encoding]::ASCII.GetBytes($name)) 0
        $row = [ordered]@{Signature=$name; Etat='enumeration_indisponible'; Revision=$null; Octets=$null; SHA256=$null; Donnees=$null}
        if ($enumerated) {
            if (!$counts.ContainsKey($id)) { $row.Etat='absente' }
            elseif ($counts[$id] -gt 1) { $row.Etat='ambigu_instances_multiples' }
            else {
                $row.Etat='lecture_indisponible'
                try {
                    [byte[]]$raw = Read-Firmware $Api $false $id
                    $row.Etat='invalide'
                    $row.Octets=$raw.Length
                    $row.SHA256=Get-Sha256 $raw
                    $row.Donnees = Decode-Acpi $name $raw
                    $row.Revision = $raw[8]
                    $row.Etat='valide'
                    if ($name -in 'DMAR','APIC' -and $row.Donnees.Partial) { $row.Etat='decodage_partiel' }
                    $Files["ACPI/$name.bin"] = $raw
                } catch {
                    # Les erreurs Win32 peuvent contenir des chemins. Le decodeur emet des messages fixes.
                    if ($row.Etat -eq 'invalide' -and $_.Exception -is [Management.Automation.RuntimeException]) {
                        $row.Motif = $_.Exception.Message
                    }
                }
            }
        }
        [pscustomobject]$row
    }
}

function Read-CoreTopology([byte[]]$Bytes) {
    for ($i=0; $i -lt $Bytes.Length; $i+=$length) {
        if ($Bytes.Length-$i -lt 32) { throw 'Entete de coeur tronquee' }
        $length = U32 $Bytes ($i+4)
        $groups = U16 $Bytes ($i+30)
        if ((U32 $Bytes $i) -ne 0 -or $groups -lt 1 -or $length -gt $Bytes.Length-$i -or
            $length -lt (32+16*$groups)) { throw 'Relation ProcessorCore invalide' }
        $masks = @(for ($n=0; $n -lt $groups; $n++) {
            $pos = $i+32+16*$n
            [pscustomobject]@{Groupe=U16 $Bytes ($pos+8); Masque=Hex64 $Bytes $pos}
        })
        [pscustomobject]@{SMT=(($Bytes[$i+8] -band 1) -ne 0); ClasseEfficacite=$Bytes[$i+9]; Groupes=$masks}
    }
}

function Get-WindowsPlatform {
    $result = [ordered]@{Modele=$null; Constructeur=$null; BIOS=$null; Demarrage='indisponible';
        SecureBoot='indisponible'; ProtectionDmaWindows='indisponible'; RevisionSpecificationUEFI=$null;
        TraductionsVtdEffectives='indetermine'; Processeurs=$null; CoeursActifs=$null}
    try {
        $pc = Get-CimInstance Win32_ComputerSystem -Property Model,Manufacturer
        $result.Modele = $pc.Model
        $result.Constructeur = $pc.Manufacturer
    } catch { }
    try { $result.BIOS = (Get-CimInstance Win32_BIOS -Property SMBIOSBIOSVersion).SMBIOSBIOSVersion } catch { }
    try {
        [uint32]$kind=0
        if ([NovaInventory.Firmware]::GetFirmwareType([ref]$kind)) {
            if ($kind -eq 1) { $result.Demarrage='BIOS' }
            if ($kind -eq 2) { $result.Demarrage='UEFI' }
        }
    } catch { }
    try {
        $sb = Confirm-SecureBootUEFI -ErrorAction Stop
        if ($sb -is [bool]) { $result.SecureBoot = if ($sb) { 'actif' } else { 'inactif' } }
    } catch { }
    try {
        $dg = Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard -Property AvailableSecurityProperties
        if ($null -ne $dg -and $null -ne $dg.AvailableSecurityProperties) {
            $result.ProtectionDmaWindows = if (3 -in $dg.AvailableSecurityProperties) { 'capacite_signalee' } else { 'capacite_non_signalee' }
        }
    } catch { }
    try {
        $result.Processeurs = @(Get-CimInstance Win32_Processor -Property Manufacturer,Name,NumberOfCores,NumberOfLogicalProcessors |
            Select-Object Manufacturer,Name,NumberOfCores,NumberOfLogicalProcessors)
    } catch { }
    try { $result.CoeursActifs = @(Read-CoreTopology ([NovaInventory.Firmware]::Cores())) } catch { }
    [pscustomobject]$result
}

function Get-PropertyValue($Id, $Name) {
    try {
        $prop = Get-PnpDeviceProperty -InstanceId $Id -KeyName ('DEVPKEY_Device_' + $Name) -ErrorAction Stop
        if ($prop.Type -notin 'Empty','Null') { $prop.Data }
    } catch { }
}

function Get-HardwareFields($Hardware, $Compatible) {
    $fields = [ordered]@{VEN=$null; DEV=$null; SUBSYS=$null; REV=$null; CC=$null; VID=$null; PID=$null; MI=$null}
    foreach ($item in (@($Hardware) + @($Compatible))) {
        if (!$item) { continue }
        foreach ($part in ([string]$item -split '[\\&]')) {
            if ($part -match '^(VEN|DEV|VID|PID)_([A-F0-9]{4})$' -or
                $part -match '^(SUBSYS)_([A-F0-9]{8})$' -or
                $part -match '^(REV)_([A-F0-9]{2}|[A-F0-9]{4})$' -or
                $part -match '^(MI)_([A-F0-9]{2})$' -or
                $part -match '^(CC)_([A-F0-9]{6}|[A-F0-9]{4})$') {
                $key=$Matches[1].ToUpperInvariant()
                $value=$Matches[2].ToUpperInvariant()
                if (!$fields[$key] -or ($key -eq 'CC' -and $value.Length -gt $fields.CC.Length)) {
                    $fields[$key]=$value
                }
            }
        }
    }
    if ($fields.SUBSYS) {
        $fields.SousSystemeConstructeur=$fields.SUBSYS.Substring(4,4)
        $fields.SousSystemePeripherique=$fields.SUBSYS.Substring(0,4)
    }
    [pscustomobject]$fields
}

function Get-Role($Node, $Fields, $Medium) {
    if ($Node.PNPClass -eq 'Bluetooth' -or @($Node.CompatibleID) -match '^USB\\Class_E0&SubClass_01&Prot_01$') { return 'Bluetooth' }
    if ($Medium -eq 'Wi-Fi') { return 'Wi-Fi' }
    switch -Regex ([string]$Fields.CC) {
        '^0200' {return 'Ethernet'}
        '^02'   {return 'Reseau_type_indetermine'}
        '^0C03' {return 'Controleur_USB'}
        '^0106' {return 'SATA'}
        '^010802' {return 'NVMe'}
        '^01'   {return 'Stockage_autre'}
        '^03'   {return 'GPU'}
        '^0604' {return 'Pont_PCI'}
        '^06'   {return 'Pont_autre'}
    }
    if ($Node.PNPDeviceID -match '^ACPI\\PNP0A0[38]\\') {return 'Racine_PCI'}
    if ($Node.PNPDeviceID -match '^USB\\ROOT_HUB' -or @($Node.CompatibleID) -match '^USB\\Class_09') {return 'Hub_USB'}
    if ($Node.PNPClass -eq 'Net') {return 'Reseau_type_indetermine'}
    return 'Autre'
}

function Read-PciLocation($Bus, $Address, $Info, $Paths) {
    $r = [ordered]@{Segment=$null; Bus=$null; Device=$null; Fonction=$null; Chemins=@()}
    if ($null -ne $Bus -and [long]$Bus -ge 0 -and [long]$Bus -le 255) { $r.Bus=[int]$Bus }
    if ($null -ne $Address -and [long]$Address -ge 0 -and [long]$Address -le 0x001f0007 -and
        ([long]$Address -band 65535) -le 7) {
        $r.Device=[int]$Address -shr 16
        $r.Fonction=[int]$Address -band 65535
    }
    # LocationInfo est localise. N'accepter que les grammaires reconnues et les BDF concordants.
    if ([string]$Info -match '^(?:PCI segment|Segment PCI)\s+(\d{1,5})[, ]+bus(?: PCI)?\s+(\d{1,3}),\s*(?:device|p.riph.rique)\s+(\d{1,2}),\s*(?:function|fonction)\s+(\d)$') {
        if ([int]$Matches[1] -le 65535 -and $null -ne $r.Bus -and $null -ne $r.Device -and
            [int]$Matches[2] -eq $r.Bus -and [int]$Matches[3] -eq $r.Device -and [int]$Matches[4] -eq $r.Fonction) {
            $r.Segment=[int]$Matches[1]
        }
    } elseif ([string]$Info -match '^(?:PCI bus|Bus PCI)\s+(\d{1,3}),\s*(?:device|p.riph.rique)\s+(\d{1,2}),\s*(?:function|fonction)\s+(\d)$' -and
        $null -ne $r.Bus -and $null -ne $r.Device -and [int]$Matches[1] -eq $r.Bus -and
        [int]$Matches[2] -eq $r.Device -and [int]$Matches[3] -eq $r.Fonction) {
        $r.Segment=0
    }
    $r.Chemins=@(foreach ($path in $Paths) {
        if ($path -match '^PCIROOT\([A-F0-9]+\)(?:#PCI\([A-F0-9]{4}\))+$') { $path.ToUpperInvariant() }
    })
    [pscustomobject]$r
}

function Get-Resources($Node) {
    try {
        $rows = @(foreach ($v in (Get-CimAssociatedInstance -InputObject $Node -Association Win32_PnPAllocatedResource -ErrorAction Stop)) {
            switch ($v.CimClass.CimClassName) {
                'Win32_DeviceMemoryAddress' { [pscustomobject]@{Type='Memoire'; Debut=[string]$v.StartingAddress; Fin=[string]$v.EndingAddress} }
                'Win32_PortResource' { [pscustomobject]@{Type='Port'; Debut=[string]$v.StartingAddress; Fin=[string]$v.EndingAddress} }
                'Win32_IRQResource' { [pscustomobject]@{Type='IRQ'; Numero=$v.IRQNumber} }
                'Win32_DMAChannel' { [pscustomobject]@{Type='DMA'; Numero=$v.DMAChannel} }
                default { [pscustomobject]@{Type='Ressource_non_decodee'} }
            }
        })
        $state = if ($rows.Count) { 'retournees' } else { 'aucune_retournee' }
        [pscustomobject]@{Etat=$state; Liste=$rows}
    } catch { [pscustomobject]@{Etat='indisponible'; Liste=@()} }
}

function Get-Devices {
    $wifi=@{}
    $networkState='disponible'
    try {
        $adapters = Get-CimInstance -Namespace root\StandardCimv2 -ClassName MSFT_NetAdapter -Filter 'HardwareInterface = TRUE' -Property PNPDeviceID,NdisPhysicalMedium,InterfaceType
        foreach ($a in $adapters) {
            if ($a.PNPDeviceID -and ($a.NdisPhysicalMedium -in 1,9 -or $a.InterfaceType -eq 71)) { $wifi[$a.PNPDeviceID]='Wi-Fi' }
        }
    } catch { $networkState='indisponible' }
    $result=[ordered]@{Etat='indisponible'; MediaNDIS=$networkState; Fonctions=@()}
    try {
        $filter = "Present = TRUE AND (PNPDeviceID LIKE 'PCI\\%' OR PNPDeviceID LIKE 'USB\\%' OR PNPDeviceID LIKE 'ACPI\\PNP0A0%' OR ((PNPClass = 'Bluetooth' OR PNPClass = 'Net') AND (PNPDeviceID LIKE 'SD\\%' OR PNPDeviceID LIKE 'ACPI\\%')))"
        $nodes=@(Get-CimInstance Win32_PnPEntity -Filter $filter -Property DeviceID,PNPDeviceID,HardwareID,CompatibleID,PNPClass |
            Sort-Object PNPDeviceID)
    } catch { return [pscustomobject]$result }
    $ids=@{}
    $parents=@{}
    $selected=@{}
    $fields=@{}
    $roles=@{}
    foreach ($node in $nodes) {
        $id=$node.PNPDeviceID
        $ids[$id]='N{0:D4}' -f (1+$ids.Count)
        $parents[$id]=Get-PropertyValue $id Parent
        $fields[$id]=Get-HardwareFields $node.HardwareID $node.CompatibleID
        $roles[$id]=Get-Role $node $fields[$id] $wifi[$id]
    }
    # Inclut les parents composites des radios USB, jamais les appareils Bluetooth appaires.
    foreach ($id in $ids.Keys) {
        if ($id -notlike 'USB\*' -or $roles[$id] -ne 'Autre') {
            $cur=$id
            while ($cur -and $ids.ContainsKey($cur) -and !$selected.ContainsKey($cur)) {
                $selected[$cur]=$true
                $cur=$parents[$cur]
            }
        }
    }
    $result.Fonctions=@(foreach ($node in $nodes) {
        $id=$node.PNPDeviceID
        if (!$selected.ContainsKey($id)) { continue }
        $parent=$parents[$id]
        $parentRef=$null
        $parentState=if ($parent) { 'hors_inventaire' } else { 'indisponible' }
        if ($parent -and $selected.ContainsKey($parent)) { $parentRef=$ids[$parent]; $parentState='rapproche' }
        $busType=($id -split '\\',2)[0]
        $loc=$null
        $res=$null
        if ($busType -eq 'PCI') {
            $loc=Read-PciLocation (Get-PropertyValue $id BusNumber) (Get-PropertyValue $id Address) (Get-PropertyValue $id LocationInfo) @(Get-PropertyValue $id LocationPaths)
            $res=Get-Resources $node
        }
        $driver=Get-PropertyValue $id DriverVersion
        if ([string]$driver -notmatch '^\d+(?:\.\d+){1,4}$') { $driver=$null }
        [pscustomobject]@{Noeud=$ids[$id]; Parent=$parentRef; EtatParent=$parentState; BusType=$busType; Role=$roles[$id]; Materiel=$fields[$id];
            PositionPCI=$loc; Ressources=$res; VersionPilote=$driver}
    })
    $result.Etat=if (@($result.Fonctions | Where-Object BusType -eq PCI).Count) { 'enumeree' } else { 'aucune_fonction_PCI_retournee' }
    [pscustomobject]$result
}

function Get-Sha256([byte[]]$Bytes) {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Get-ReportText($Inventory) {
    $p=$Inventory.Plateforme
    "NovaOS - inventaire materiel Windows"
    "Date UTC : $($Inventory.DateUtc)"
    "Modele : $($p.Modele) ; constructeur : $($p.Constructeur) ; BIOS : $($p.BIOS)"
    "Demarrage : $($p.Demarrage) ; Secure Boot : $($p.SecureBoot)"
    "Protection DMA selon Windows : $($p.ProtectionDmaWindows)"
    "Etat effectif des traductions VT-d : indetermine"
    foreach ($t in $Inventory.ACPI) { "ACPI $($t.Signature) : $($t.Etat)" }
    "Topologie PnP : $($Inventory.Topologie.Etat) ; classification NDIS : $($Inventory.Topologie.MediaNDIS)"
    foreach ($d in $Inventory.Topologie.Fonctions) {
        $h=$d.Materiel
        "$($d.Noeud) parent=$($d.Parent) $($d.BusType) $($d.Role) VEN=$($h.VEN) DEV=$($h.DEV) SUBSYS=$($h.SUBSYS) REV=$($h.REV) VID=$($h.VID) PID=$($h.PID)"
    }
    "inventaire.json contient les details. Un champ null indique une information indisponible ou inapplicable."
    "Les relations firmware de la MADT et la topologie active Windows sont deux observations distinctes."
}

function Save-InventoryZip($Folder, $Model, [datetime]$Time, $Files) {
    Add-Type -AssemblyName System.IO.Compression
    $slug=([string]$Model -replace '[^a-zA-Z0-9._-]+','-').Trim('-','.')
    if (!$slug) { $slug='modele-indisponible' }
    $slug=$slug.Substring(0,[Math]::Min(80,$slug.Length))
    $stamp=$Time.ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ')
    $tag=[Guid]::NewGuid().ToString('N')
    $name="NovaOS-inventaire-$slug-$stamp-$tag.zip"
    $dest=Join-Path $Folder $name
    $tmp=Join-Path $Folder ('.'+$name+'.part')
    $digests=@{}
    $lines=foreach ($key in @($Files.Keys | Sort-Object)) {
        $digests[$key]=Get-Sha256 $Files[$key]
        "$($digests[$key])  $key"
    }
    $Files['SHA256SUMS']=[Text.Encoding]::ASCII.GetBytes(($lines -join [char]10)+[char]10)
    $digests['SHA256SUMS']=Get-Sha256 $Files['SHA256SUMS']
    $stream=[IO.File]::Open($tmp,'CreateNew','ReadWrite','None')
    try {
        try {
            $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$true)
            try {
                foreach ($key in $Files.Keys) {
                    $out=$zip.CreateEntry($key).Open()
                    try { $out.Write($Files[$key],0,$Files[$key].Length) } finally { $out.Dispose() }
                }
            } finally { $zip.Dispose() }
            $stream.Flush($true)
            $stream.Position=0
            $reader=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read,$true)
            try {
                $seen=@{}
                foreach ($entry in $reader.Entries) {
                    $key=$entry.FullName
                    if (!$Files.Contains($key) -or $seen.ContainsKey($key) -or $entry.Length -ne $Files[$key].Length) {
                        throw 'Liste ou taille incoherente dans le ZIP'
                    }
                    $seen[$key]=$true
                    $inputStream=$entry.Open()
                    $sha=[Security.Cryptography.SHA256]::Create()
                    try { $actual=[BitConverter]::ToString($sha.ComputeHash($inputStream)).Replace('-','') }
                    finally { $sha.Dispose(); $inputStream.Dispose() }
                    if ($actual -ne $digests[$key]) { throw 'Empreinte incoherente dans le ZIP' }
                }
                if ($seen.Count -ne $Files.Count) { throw 'Archive incomplete' }
            } finally { $reader.Dispose() }
        } finally { $stream.Dispose() }
        [IO.File]::Move($tmp,$dest)
    } finally { if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) } }
    $dest
}

function New-InventoryFiles($Files, [datetime]$Date, [scriptblock]$Api) {
    $platform=Get-WindowsPlatform
    $tables=@(Get-AcpiInventory $Api $files)
    $dmar=$tables | Where-Object Signature -eq DMAR
    $vtd=[ordered]@{DeclarationDMAR=$dmar.Etat; NombreDRHD=$null; OptInPlateformeDMA=$null;
        TraductionsActivesParUnite='indetermine'; IsolationParPeripherique='indetermine'}
    if ($dmar.Etat -in 'valide','decodage_partiel') {
        $vtd.NombreDRHD=@($dmar.Donnees.Entries | Where-Object Type -eq 0).Count
        $vtd.OptInPlateformeDMA=(($dmar.Donnees.Flags -band 4) -ne 0)
    }
    $inventory=[pscustomobject]@{Schema=1; VTd=$vtd; DateUtc=$date.ToString('o'); Plateforme=$platform; ACPI=$tables;
        Topologie=Get-Devices; FinUtc=[datetime]::UtcNow.ToString('o')}
    $files['inventaire.json']=[Text.Encoding]::UTF8.GetBytes(($inventory | ConvertTo-Json -Depth 16))
    $files['rapport.txt']=[Text.Encoding]::UTF8.GetBytes(((Get-ReportText $inventory) -join [Environment]::NewLine)+[Environment]::NewLine)
    return $platform
}

function Invoke-HardwareInventory {
    if ($env:OS -ne 'Windows_NT' -or ![Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
        throw 'Utiliser Windows PowerShell x64 sur le PC a inventorier.'
    }
    try {
        Initialize-AcpiNative
        $folder=[NovaInventory.Firmware]::Downloads()
    } catch {
        # Si la politique Windows interdit Add-Type, le fournisseur Shell peut encore localiser le dossier.
        try { $folder=(New-Object -ComObject Shell.Application).NameSpace('shell:Downloads').Self.Path }
        catch { throw 'Dossier Telechargements indisponible via Windows.' }
    }
    if (!$folder -or $folder -notmatch '^[a-z]:\\' -or ![IO.Directory]::Exists($folder) -or
        [IO.DriveInfo]::new([IO.Path]::GetPathRoot($folder)).DriveType -ne [IO.DriveType]::Fixed) {
        throw 'Le dossier Telechargements doit etre local et disponible.'
    }
    for ($dir=[IO.DirectoryInfo]::new($folder); $null -ne $dir; $dir=$dir.Parent) {
        if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Dossier Telechargements redirige par un lien.' }
    }
    $date=[datetime]::UtcNow
    $files=[ordered]@{}
    $platform=New-InventoryFiles $files $date {param($e,$id,$p,$n) [NovaInventory.Firmware]::Read($e,$id,$p,$n)}
    $dest=Save-InventoryZip $folder $platform.Modele $date $files
    Write-Output ("Archive verifiee dans Telechargements : " + [IO.Path]::GetFileName($dest))
    Write-Output ("SHA-256 du ZIP : " + (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash)
}

if ($MyInvocation.InvocationName -ne '.') { Invoke-HardwareInventory }
