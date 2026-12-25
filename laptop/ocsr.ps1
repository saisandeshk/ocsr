# Puts ocsr on this Windows laptop. The line to paste is the one ./ocsr prints on your machine:
#   $ocsr='you@machine'; irm https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/ocsr.ps1 | iex
#
# It fetches the installer of the newest release, checks it, and runs it: that puts the app in your own folder, without an
# administrator. Then the app opens. Nothing else stays here. To take it off: Settings, Apps, Installed apps.
#
# Plain ASCII, as Windows PowerShell 5.1 reads it in the laptop's own code page. No `exit`: pasted, it would close the window.
& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  $from = if ($env:OCSR_RELEASES) { $env:OCSR_RELEASES } else { 'https://github.com/saisandeshk/ocsr/releases' }
  $home_ = [Environment]::GetFolderPath('LocalApplicationData')
  $app = Join-Path $home_ 'Programs\ocsr\ocsr.exe'
  $entry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\io.github.saisandeshk.ocsr'
  $system = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment'

  # TLS 1.2, where an old .NET does not begin with it.
  $net = [Net.ServicePointManager]
  if ([int]$net::SecurityProtocol) { $net::SecurityProtocol = $net::SecurityProtocol -bor 3072 }

  function fetch($url, $file, $size) { # goes on where an earlier one broke off, and says how far it is
    $have = 0
    if (Test-Path -LiteralPath $file) { $have = (Get-Item -LiteralPath $file).Length }
    if ($have -ge $size) { return }
    $ask = [Net.WebRequest]::Create($url)
    $ask.ReadWriteTimeout = 60000
    if ($have) { $ask.AddRange([long]$have) }
    $answer = $ask.GetResponse()
    if ([int]$answer.StatusCode -ne 206) { $have = 0 }
    $to = [IO.File]::Open($file, $(if ($have) { 'Append' } else { 'Create' }))
    try {
      $in = $answer.GetResponseStream()
      $part = New-Object byte[] 262144
      $said = -1
      while (($n = $in.Read($part, 0, $part.Length)) -gt 0) {
        $to.Write($part, 0, $n)
        $have += $n
        $now = [int][Math]::Floor($have / 1e6)
        if ($now -ne $said) { Write-Host "`r  Fetching ocsr, $now of $([int]($size / 1e6)) MB " -NoNewline; $said = $now }
      }
    } finally { $to.Close(); $answer.Close(); Write-Host '' }
    if ($have -lt $size) { throw 'The download broke off.' }
  }

  function launch($file, $with) { # a virus scanner may hold a new file for some seconds
    foreach ($i in 1..40) {
      try { return [Diagnostics.Process]::Start($file, $with) }
      catch { if ($i -eq 40 -or $_.Exception.InnerException.NativeErrorCode -notin 5, 32) { throw } }
      Start-Sleep -Milliseconds 500
    }
  }

  function install {
    $new = Invoke-RestMethod "$from/latest/download/latest.json" -UseBasicParsing
    if ($new -is [string]) { $new = ConvertFrom-Json $new }
    $there = (Get-ItemProperty $entry -ErrorAction SilentlyContinue).DisplayVersion
    if ($there -eq $new.version -and (Test-Path -LiteralPath $app)) { return }

    $kind = "$env:PROCESSOR_ARCHITECTURE $((Get-ItemProperty $system -ErrorAction SilentlyContinue).PROCESSOR_ARCHITECTURE)"
    $name = if ($kind -match 'ARM64') { 'ocsr-setup-arm64.exe' } else { 'ocsr-setup.exe' }
    $file = Join-Path ([IO.Path]::GetTempPath()) "$($new.version)-$name"
    foreach ($i in 1..5) {
      try { fetch "$from/download/v$($new.version)/$name" $file $new.files.$name.size; break }
      catch { if ($i -eq 5) { throw }; Start-Sleep -Seconds $i }
    }
    # Not with Get-FileHash: a Windows PowerShell that a newer PowerShell started does not find it.
    $sum = [Security.Cryptography.SHA512]::Create()
    $in = [IO.File]::OpenRead($file)
    try { $hash = [BitConverter]::ToString($sum.ComputeHash($in)) -replace '-' } finally { $in.Close() }
    if ($hash -ne $new.files.$name.sha512) {
      Remove-Item -LiteralPath $file -Force
      throw 'What arrived is damaged. Paste the line again.'
    }

    # The app takes the place of an ocsr that opened in a browser (browser.ps1). Where the app has run, the folder is its own.
    $old = Join-Path $home_ 'ocsr\ocsr.ps1'
    if ((Test-Path -LiteralPath $old) -and -not (Test-Path -LiteralPath (Join-Path $home_ 'ocsr\app'))) {
      $shell = Join-Path $PSHOME $(if ($PSVersionTable.PSEdition -eq 'Core') { 'pwsh' } else { 'powershell.exe' })
      $null = & $shell -NoProfile -ExecutionPolicy Bypass -File $old uninstall
      if (Test-Path -LiteralPath $old) { throw 'The ocsr of before is still open. Close its window, then paste the line again.' }
    }

    Write-Host '  Installing it.'
    $setup = launch $file '/S'
    $setup.WaitForExit()
    Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    if ($setup.ExitCode -or -not (Test-Path -LiteralPath $app)) { throw "The installer gave up ($($setup.ExitCode))." }
  }

  function why($e) { # as a sentence
    while ($e.InnerException) { $e = $e.InnerException }
    if ($e.NativeErrorCode -eq 4551) { return "Windows' Smart App Control stops programs it does not know." }
    if ($e.NativeErrorCode -eq 1260) { return 'The rules of this laptop do not allow it.' }
    if ($e.NativeErrorCode -in 2, 5, 225, 226) { return 'The virus scanner of this laptop stopped it.' }
    return $e.Message
  }

  try {
    Write-Host ''
    # One that is open keeps itself fresh, and one that is here opens without a way to GitHub too.
    $here = Test-Path -LiteralPath $app
    if (-not ($here -and (Get-Process ocsr -ErrorAction SilentlyContinue))) {
      try { install } catch { if (-not $here -or -not (Test-Path -LiteralPath $app)) { throw } }
    }
    $link = if ($ocsr) { 'ocsr://add?to=' + [Uri]::EscapeDataString($ocsr) } else { 'ocsr://open' }
    $p = launch $app "-- $link"
    if ($p.WaitForExit(3000) -and $p.ExitCode) { throw "It ends as soon as it starts ($($p.ExitCode))." }
    Write-Host '  ocsr is on this laptop and opens now. The password it asks for is the one of your machine.' -ForegroundColor Green
    Write-Host '  From here on it is the ocsr icon, on the desktop and in the Start menu.'
  } catch {
    Write-Host "  The app could not be installed. $(why $_.Exception)" -ForegroundColor Red
    Write-Host '  Your desk also opens in Brave or Edge. For that, paste this:'
    Write-Host ''
    Write-Host "  `$ocsr='$ocsr'; irm https://raw.githubusercontent.com/saisandeshk/ocsr/main/laptop/browser.ps1 | iex"
  }
  Write-Host ''
}
