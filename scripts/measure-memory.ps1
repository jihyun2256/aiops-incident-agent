<#
.SYNOPSIS
  WSL2 메모리(VmmemWSL)를 5초 간격으로 기록하고 요약합니다. (NFR6.1, NFR6.2, NFR6.4)

.DESCRIPTION
  Windows PowerShell 에서 실행합니다. Ctrl+C 로 멈추면 최대값과 호스트 상태를 요약합니다.
  통과 기준: 최대 작업 집합 크기가 5GB(5120MB) 이하.
  기록은 CSV 파일(시각, 작업 집합 MB)로 남습니다.

.EXAMPLE
  .\scripts\measure-memory.ps1 -OutFile .\measure-idle.csv
  .\scripts\measure-memory.ps1 -OutFile .\measure-scenario-a.csv -DurationMinutes 15
#>
param(
    [string]$OutFile = ".\measure-memory.csv",
    [int]$IntervalSeconds = 5,
    [int]$DurationMinutes = 0,
    [int]$LimitMB = 5120
)

$ErrorActionPreference = "Stop"

function Write-Summary {
    param([string]$Path, [int]$Limit)
    $rows = Import-Csv -Path $Path
    if (-not $rows) {
        Write-Host "[measure-memory] 기록된 값이 없습니다. vmmemWSL 프로세스가 있는지 확인하세요."
        return
    }
    $max = ($rows | ForEach-Object { [double]$_.WorkingSetMB } | Measure-Object -Maximum).Maximum
    $os = Get-CimInstance Win32_OperatingSystem
    $freeMemMB = [math]::Round($os.FreePhysicalMemory / 1024)
    $totalMemMB = [math]::Round($os.TotalVisibleMemorySize / 1024)
    $drive = Get-PSDrive -Name C
    $freeDiskGB = [math]::Round($drive.Free / 1GB, 1)

    Write-Host ""
    Write-Host "[measure-memory] ===== 요약 ====="
    Write-Host ("측정 횟수: {0}" -f @($rows).Count)
    Write-Host ("VmmemWSL 최대 작업 집합: {0} MB (기준 {1} MB 이하)" -f $max, $Limit)
    if ($max -le $Limit) { Write-Host "메모리 판정: 통과" } else { Write-Host "메모리 판정: 실패" }
    Write-Host ("Windows 메모리 여유: {0} MB / 전체 {1} MB (기록만, 통과 기준 아님)" -f $freeMemMB, $totalMemMB)
    Write-Host ("호스트 C: 남은 디스크: {0} GB (기준 10 GB 이상)" -f $freeDiskGB)
    if ($freeDiskGB -ge 10) { Write-Host "디스크 판정: 통과" } else { Write-Host "디스크 판정: 실패" }

    # 배포판(Ubuntu 등)의 디스크 위치는 레지스트리의 BasePath 에 있고, Docker Desktop 디스크는 Docker 폴더에 있다.
    $searchPaths = @("$env:LOCALAPPDATA\Docker", "$env:LOCALAPPDATA\Packages")
    $lxss = Get-ChildItem -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss" -ErrorAction SilentlyContinue
    foreach ($key in $lxss) {
        $base = (Get-ItemProperty -Path $key.PSPath -ErrorAction SilentlyContinue).BasePath
        if ($base) { $searchPaths += ($base -replace '^\\\\\?\\', '') }
    }
    $vhdx = Get-ChildItem -Path ($searchPaths | Select-Object -Unique) `
        -Recurse -Filter "*.vhdx" -ErrorAction SilentlyContinue | Sort-Object FullName -Unique
    foreach ($file in $vhdx) {
        Write-Host ("WSL2 가상 디스크: {0} = {1} GB" -f $file.FullName, [math]::Round($file.Length / 1GB, 2))
    }
}

"Time,WorkingSetMB" | Set-Content -Path $OutFile -Encoding UTF8
Write-Host "[measure-memory] 기록 시작: $OutFile (Ctrl+C 로 종료)"
$endAt = if ($DurationMinutes -gt 0) { (Get-Date).AddMinutes($DurationMinutes) } else { $null }

try {
    while ($true) {
        $proc = Get-Process -Name vmmemWSL -ErrorAction SilentlyContinue
        if ($proc) {
            $mb = [math]::Round($proc.WorkingSet64 / 1MB)
            ("{0},{1}" -f (Get-Date -Format "o"), $mb) | Add-Content -Path $OutFile -Encoding UTF8
        }
        if ($endAt -and (Get-Date) -ge $endAt) { break }
        Start-Sleep -Seconds $IntervalSeconds
    }
}
finally {
    Write-Summary -Path $OutFile -Limit $LimitMB
}
