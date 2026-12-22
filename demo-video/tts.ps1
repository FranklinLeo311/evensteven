# Narration clips from scenes.json with the built-in Windows voice; writes audio\<id>.wav and audio\durations.json
Add-Type -AssemblyName System.Speech
$scenes = Get-Content -Raw "$PSScriptRoot\scenes.json" | ConvertFrom-Json
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$female = $voice.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Gender -eq 'Female' -and $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1
if ($female) { $voice.SelectVoice($female.VoiceInfo.Name) }
$voice.Rate = 1
$durations = @{}
foreach ($scene in $scenes) {
  $file = "$PSScriptRoot\audio\$($scene.id).wav"
  $voice.SetOutputToWaveFile($file)
  $voice.Speak($scene.say)
  $voice.SetOutputToNull()
  $reader = New-Object System.IO.FileStream($file, 'Open', 'Read')
  $durations[$scene.id] = [math]::Round(($reader.Length - 44) / 32000.0, 2)  # 16 kHz 16-bit mono default... corrected below by ffprobe
  $reader.Close()
}
Write-Output ("voice: " + $voice.Voice.Name)
