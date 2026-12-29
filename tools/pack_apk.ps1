# Cloud-pack APK, detached from shell session.
$ErrorActionPreference = "Continue"
$log = "E:\PycharmProjects\comprehensive_quality\.runtime\pack_android3.log"
"START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $log -Encoding utf8
& "E:\Tools\HBuilderX\cli.exe" pack --project "E:\PycharmProjects\comprehensive_quality\mobile" --platform android --android.packagename "com.airuide.evaluation" --android.androidpacktype 1 --ignoreWarnings true *>> $log
"EXIT=$LASTEXITCODE" | Out-File -Append $log -Encoding utf8
"DONE $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File -Append $log -Encoding utf8
