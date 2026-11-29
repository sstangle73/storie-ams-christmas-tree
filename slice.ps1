# Slice a project 3MF with the Bambu Studio CLI and print a summary. Never sends anything to the printer.
#   pwsh -NoProfile -File slice.ps1 -Out <folder> [-In <project.3mf>]
param([Parameter(Mandatory)][string]$Out, [string]$In = "$PSScriptRoot\Storie_AMS_Christmas_Tree.3mf")
$Out = [IO.Path]::GetFullPath($Out, $PSScriptRoot)
$In = [IO.Path]::GetFullPath($In, $PSScriptRoot)
if (Test-Path $Out) { Get-ChildItem $Out | Remove-Item -Recurse -Force }  # keep the folder (a sync client may hold it open)
New-Item -ItemType Directory $Out -Force | Out-Null
Start-Process "C:\Program Files\Bambu Studio\bambu-studio.exe" -ArgumentList "--slice 0 --outputdir `"$Out`" --export-3mf out.3mf `"$In`"" -Wait
$py = "$PSScriptRoot\.venv\Scripts\python.exe"; if (-not (Test-Path $py)) { $py = "python" }
& $py "$PSScriptRoot\summarise_slice.py" $Out
