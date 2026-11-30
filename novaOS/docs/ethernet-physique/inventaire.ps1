# Windows PowerShell 5.1. Lecture PnP locale uniquement. Read-only, filtered output.
$ErrorActionPreference = 'Stop'
$regle = '^PCI\\VEN_(?<ven>[0-9A-F]{4})&DEV_(?<dev>[0-9A-F]{4})&SUBSYS_(?<sub>[0-9A-F]{8})&REV_(?<rev>[0-9A-F]{2})$'
foreach ($nic in (Get-PnpDevice -Class Net -PresentOnly)) {
    $materiel = (Get-PnpDeviceProperty -InstanceId $nic.InstanceId -KeyName 'DEVPKEY_Device_HardwareIds' -ErrorAction SilentlyContinue).Data
    foreach ($id in $materiel) {
        if ($id -notmatch $regle) { continue }
        $ven, $dev, $sub, $rev = $Matches.ven, $Matches.dev, $Matches.sub, $Matches.rev
        if ("$ven/$dev" -notin @('1969/E0A1','8086/15FC')) { continue }
        $bus = (Get-PnpDeviceProperty -InstanceId $nic.InstanceId -KeyName 'DEVPKEY_Device_BusNumber' -ErrorAction SilentlyContinue).Data
        $adresse = (Get-PnpDeviceProperty -InstanceId $nic.InstanceId -KeyName 'DEVPKEY_Device_Address' -ErrorAction SilentlyContinue).Data
        $slot = $null
        $fonction = $null
        if ($null -ne $adresse -and ([uint32]$adresse -shr 16) -le 31 -and ([uint32]$adresse -band 65535) -le 7) {
            $slot = [uint32]$adresse -shr 16
            $fonction = [uint32]$adresse -band 65535
        }
        [pscustomobject]@{ Vendor=$ven; Device=$dev; SubsystemVendor=$sub.Substring(4); SubsystemDevice=$sub.Substring(0,4); Revision=$rev; Bus=$bus; Slot=$slot; Function=$fonction }
        break
    }
}
