#!/usr/bin/env pwsh
# Deploy dan jalankan PHASE 4.4.4 dan 4.4.8 audit scripts ke server remote
# READ-ONLY — hanya query dan observasi

$REMOTE = "bmkg@10.20.229.43"
$SSH_KEY = "$env:USERPROFILE\.ssh\id_rsa"

$A444 = Get-Content "d:\opt\pimes\laws\a444.b64" -Raw
$A448 = Get-Content "d:\opt\pimes\laws\a448.b64" -Raw

function Run-RemoteAudit {
    param([string]$Label, [string]$B64Content)
    
    Write-Host ""
    Write-Host "============================================================"
    Write-Host "  RUNNING: $Label"
    Write-Host "============================================================"
    
    $cmd = "echo '$B64Content' | base64 -d > /tmp/${Label}.sh && chmod +x /tmp/${Label}.sh && sudo bash /tmp/${Label}.sh ; rm -f /tmp/${Label}.sh"
    
    ssh -i $SSH_KEY -o StrictHostKeyChecking=no $REMOTE $cmd
}

Write-Host "==================================================================="
Write-Host "PHASE 4.4 FORENSIC AUDIT SEQUENCE -- $(Get-Date -Format 'u')"
Write-Host "==================================================================="

Run-RemoteAudit -Label "phase4_4_4_audit" -B64Content $A444
Write-Host ""
Write-Host "--- 4.4.4 SELESAI. Lanjut ke 4.4.8... ---"
Start-Sleep -Seconds 2
Run-RemoteAudit -Label "phase4_4_8_audit" -B64Content $A448

Write-Host ""
Write-Host "==================================================================="
Write-Host "KEDUA AUDIT SELESAI -- $(Get-Date -Format 'u')"
Write-Host "==================================================================="
