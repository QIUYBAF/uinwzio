param([ValidateRange(3,60)][int]$Seconds=12)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$n=[Environment]::ProcessorCount
function Get-Ops01Sample {
 $st=Get-Content -Raw -Encoding utf8 '.\local\status.json'|ConvertFrom-Json
 $targetPid=$st.pid
 $p=Get-Process -Name QQ,node,pythonw -ErrorAction SilentlyContinue| Where-Object { $_.Id -eq $targetPid -or $_.Path -match 'SnowLuma-Astra\\node.exe$|Tencent\\QQNT\\QQ.exe$' }
 @($p|ForEach-Object {[PSCustomObject]@{id=$_.Id;name=$_.ProcessName;cpu=$_.TotalProcessorTime.TotalSeconds;rss=$_.WorkingSet64;private=$_.PrivateMemorySize64}})
}
$time=Get-Date;$before=Get-Ops01Sample;Start-Sleep -Seconds $Seconds;$after=Get-Ops01Sample;$sec=((Get-Date)-$time).TotalSeconds;
$result=foreach($row in ($after|Group-Object -Property name)){$samples=$row.Group;$startg=@($before|Where-Object {$_.id -in $samples.id});$diff=($samples|Measure-Object cpu -Sum).Sum-($startg|Measure-Object cpu -Sum).Sum;[PSCustomObject]@{component=$row.Name;count=$row.Count;same_processes=($startg.Count -eq $samples.Count);total_cpu_pct=[math]::Round(100*$diff/$sec/$n,4);working_set_MiB=[math]::Round(($samples|Measure-Object rss -Sum).Sum/1MB,1);private_MiB=[math]::Round(($samples|Measure-Object private -Sum).Sum/1MB,1)}}
$summary=[PSCustomObject]@{at=(Get-Date -Format o);duration=[math]::Round($sec,2);logical_processors=$n;measured=$result;source="Get-Process CPU time and working sets, shared pages may repeat";network="unknown"}
$summary|ConvertTo-Json -Depth 5|Set-Content -LiteralPath '.\local\resources.json' -Encoding utf8
$summary|ConvertTo-Json -Depth 5
