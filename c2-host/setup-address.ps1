# PoeLLM host C2 - plant the C2 address + open the firewall.
# Run ELEVATED (as Administrator) on the Windows host.
#
#   .\setup-address.ps1           # add 92.119.165.74/32 to the bridged adapter + firewall
#   .\setup-address.ps1 -Remove   # undo both
#
# Why: the implant resolves the C2 from the published poem -> 92.119.165.74.
# Giving this Windows box that address (strong-host model) makes the Kali
# implant talk to THIS machine instead of its own loopback.

param(
    [string]$Address  = "92.119.165.74",
    [int]   $Prefix   = 32,
    [string]$Adapter  = "Ethernet",                          # the bridged LAN NIC (192.168.1.6)
    [int[]] $Ports    = 81,3778,5001,5002,8080,9999,
    [switch]$Remove
)

$rule = "PoeLLM host C2"

if ($Remove) {
    Remove-NetIPAddress -IPAddress $Address -InterfaceAlias $Adapter -Confirm:$false -ErrorAction SilentlyContinue
    Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue
    "removed $Address from '$Adapter' and firewall rule '$rule'"
    return
}

# 1) plant the resolved C2 address on the bridged adapter
if (-not (Get-NetIPAddress -IPAddress $Address -ErrorAction SilentlyContinue)) {
    New-NetIPAddress -IPAddress $Address -PrefixLength $Prefix -InterfaceAlias $Adapter -ErrorAction Stop | Out-Null
    "added $Address/$Prefix to '$Adapter'"
} else {
    "$Address already present"
}

# 2) allow the implant's channels through the firewall
if (-not (Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $rule -Direction Inbound -Action Allow `
        -Protocol TCP -LocalPort $Ports -ErrorAction Stop | Out-Null
    "opened TCP $($Ports -join ',')"
} else {
    "firewall rule '$rule' already present"
}

Get-NetIPAddress -IPAddress $Address |
    Select-Object InterfaceAlias,IPAddress,PrefixLength | Format-Table -AutoSize
