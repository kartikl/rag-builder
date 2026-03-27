# PowerShell script to expand WSL2 virtual disk to 100GB
# Run this as Administrator

# Step 1: Shutdown WSL
Write-Host "Shutting down WSL..." -ForegroundColor Yellow
wsl --shutdown

# Wait a few seconds
Start-Sleep -Seconds 3

# Step 2: Find the WSL2 virtual disk location
Write-Host "`nLocating WSL2 virtual disk..." -ForegroundColor Yellow
$distroName = "docker-desktop-data"  # Change this to your distribution name if different
# Common locations:
# - Docker Desktop: C:\Users\<username>\AppData\Local\Docker\wsl\data\ext4.vhdx
# - Ubuntu: C:\Users\<username>\AppData\Local\Packages\CanonicalGroupLimited.Ubuntu*\LocalState\ext4.vhdx

$dockerDataPath = "$env:LOCALAPPDATA\Docker\wsl\data\ext4.vhdx"
$dockerDistroPath = "$env:LOCALAPPDATA\Docker\wsl\distro\ext4.vhdx"

Write-Host "`nPossible disk locations:" -ForegroundColor Cyan
Write-Host "  Docker Data: $dockerDataPath"
Write-Host "  Docker Distro: $dockerDistroPath"
Write-Host "`nTo find your WSL distributions, run: wsl --list -v"
Write-Host "Then locate the VHD file at: %LOCALAPPDATA%\Docker\wsl\<distro-name>\ext4.vhdx"

# Step 3: Create diskpart script
Write-Host "`nTo expand the disk to 100GB, follow these steps:" -ForegroundColor Green
Write-Host "1. Find your ext4.vhdx file location (paths shown above)"
Write-Host "2. Create a diskpart script file (expand-disk.txt) with the following content:"
Write-Host ""
Write-Host "   select vdisk file=`"C:\Path\To\Your\ext4.vhdx`""
Write-Host "   expand vdisk maximum=102400"
Write-Host "   exit"
Write-Host ""
Write-Host "3. Run as Administrator: diskpart /s expand-disk.txt"
Write-Host "4. Start WSL and resize the partition:"
Write-Host "   wsl -d <your-distro-name>"
Write-Host "   sudo mount -t devtmpfs none /dev"
Write-Host "   sudo resize2fs /dev/sdc"
Write-Host ""

# Step 4: Offer to create the diskpart script
$createScript = Read-Host "Do you want to create the diskpart script? (Y/N)"
if ($createScript -eq "Y" -or $createScript -eq "y") {
    $vhdPath = Read-Host "Enter the full path to your ext4.vhdx file"
    
    $diskpartScript = @"
select vdisk file="$vhdPath"
expand vdisk maximum=102400
exit
"@
    
    $scriptPath = "expand-disk.txt"
    $diskpartScript | Out-File -FilePath $scriptPath -Encoding ASCII
    
    Write-Host "`nDiskpart script created: $scriptPath" -ForegroundColor Green
    Write-Host "Run as Administrator: diskpart /s $scriptPath" -ForegroundColor Yellow
}

Write-Host "`nDone!" -ForegroundColor Green
