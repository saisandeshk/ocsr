# ocsr without the app (ocsr.ps1), for a Windows laptop that refuses it: opens your desk in a window of Brave or Edge, and keeps the
# way to your machine open while it is there. It is set up with: $ocsr='you@machine'; irm .../laptop/browser.ps1 | iex
# After that this file, as ocsr.ps1, and the helper come from the machine itself, so the two always fit. Linux has browser.sh,
# which does the same in the same order: change them together.
#
# Everything is in %LOCALAPPDATA%\ocsr:
#   settings          use=<machine>  browser=auto|brave|chromium|edge|chrome|C:\a\path  window=own|everyday
#   machines\<name>   to=you@host[:port] or wsl:<distribution>, port= and key= of its desk, local= the port on this laptop
#   key               opens nothing but these machines   helper\  the browser extension   profile\  the window's own browser profile
#
# It runs in Windows PowerShell 5.1 and in PowerShell 7, and never needs an administrator. Three things to keep in mind:
# only plain ASCII (5.1 reads this file in the laptop's own code page), no `exit` outside a file (pasted, it would close
# the window), and arguments for other programs go through `quote` (5.1 drops empty ones and breaks inner quotes).
& {
  $ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
  # Started by PowerShell 7, Windows PowerShell looks for its own commands in folders of the other, and finds none that work.
  if ($PSVersionTable.PSEdition -eq 'Desktop') { $env:PSModulePath = ($env:PSModulePath -split ';' | Where-Object { $_ -notmatch '[\\/]PowerShell[\\/]' }) -join ';' }
  $dir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'ocsr'; $settings = Join-Path $dir 'settings'
  $o = @{ at = ''; m = ''; to = ''; port = ''; key = ''; near = ''; name = ''; target = ''; ssh = @(); browser = ''; kind = ''; icon = $false }
  $shell = if ($env:SystemRoot) { Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe' } else { (Get-Process -Id $PID).Path }

  # -- Saying things ----------------------------------------------------------

  function line([string[]]$text) { foreach ($t in $text) { Write-Host ('  ' + $t).TrimEnd() } }
  function row($label, $text, $color = 'Gray') { Write-Host ('  ' + $label.PadRight(9)) -NoNewline -ForegroundColor DarkGray; Write-Host $text -ForegroundColor $color }
  # The first sentence says what happened, the others what to do about it. The last `catch` shows them.
  function die([string]$what, [string[]]$todo = @()) { $e = New-Object Exception $what; $e.Data['ocsr'] = $todo; throw $e }

  # -- Files and other programs ------------------------------------------------

  function save($file, $text) { # whole or not at all, and never missing (as with Move-Item, which first deletes); a reader may be holding the old one for a moment
    $file = [IO.Path]::GetFullPath($file); [IO.File]::WriteAllText("$file.$PID", $text)
    foreach ($i in 1..20) { try { if ([IO.File]::Exists($file)) { [IO.File]::Replace("$file.$PID", $file, [NullString]::Value) } else { [IO.File]::Move("$file.$PID", $file) }; return } catch { Start-Sleep -Milliseconds 25 } }
  }
  function read($file) { foreach ($i in 1..20) { try { if (Test-Path -LiteralPath $file) { return [IO.File]::ReadAllText($file).Trim() }; return '' } catch { Start-Sleep -Milliseconds 25 } } }
  function get($file, $name) { foreach ($l in ("$(read $file)" -split "`r?`n")) { if ($l.StartsWith("$name=")) { return $l.Substring($name.Length + 1) } }; return '' }
  function put($file, $name, $value) { $rest = @("$(read $file)" -split "`r?`n" | Where-Object { $_ -and -not $_.StartsWith("$name=") }); save $file ((($rest + "$name=$value") -join "`n") + "`n") }
  function drop($path) { if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force } }
  function quote([string[]]$list) { ($list | ForEach-Object { if ($_ -eq '' -or $_ -match '[\s"]') { '"' + (($_ -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1') + '"' } else { $_ } }) -join ' ' }
  function hidden($program, [string[]]$list, [switch]$piped, $in = [IO.Path]::GetTempPath()) { # starts a program without a window
    $i = New-Object Diagnostics.ProcessStartInfo; $i.FileName = $program; $i.Arguments = quote $list; $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.WorkingDirectory = $in
    if ($program -eq $shell) { $i.EnvironmentVariables.Remove('PSModulePath') } # it knows its own folders best
    $i.RedirectStandardInput = $i.RedirectStandardOutput = $i.RedirectStandardError = [bool]$piped; [Diagnostics.Process]::Start($i)
  }
  function run($program, [string[]]$list, $file = '', $in = [IO.Path]::GetTempPath()) { # runs it to its end: its code, and what it said or a file with that
    $p = hidden $program $list -piped -in $in; $p.StandardInput.Close(); $err = $p.StandardError.ReadToEndAsync()
    if ($file) { $f = [IO.File]::Create($file); try { $p.StandardOutput.BaseStream.CopyTo($f) } finally { $f.Close() }; $out = '' } else { $out = $p.StandardOutput.ReadToEnd() }
    $p.WaitForExit(); @{ code = $p.ExitCode; out = $out; err = $err.Result }
  }
  function program($name, [string[]]$places) { # where it is, or nothing
    $c = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1; if ($c) { return $c.Path }
    foreach ($p in $places) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
  }
  function under($base, $rest) { if ($base) { Join-Path $base $rest } }

  # -- Reaching the machine ----------------------------------------------------

  function machine { # the one in use
    $o.at = get $settings 'use'; $o.m = Join-Path (Join-Path $dir 'machines') "$($o.at)"; if (-not $o.at -or -not (Test-Path -LiteralPath $o.m)) { die 'ocsr does not know your machine yet.' 'Run ./ocsr there, and paste the line it prints here.' }
    $o.to = get $o.m 'to'; $o.port = get $o.m 'port'; $o.key = get $o.m 'key'; $o.near = get $o.m 'local'; reach
  }
  function reach { # $o.to -> how to call ssh, or wsl
    if ($o.to -match '^wsl:([\w.-]+)$') { $o.target = $Matches[1]; $o.ssh = @(); $o.program = program 'wsl.exe'; if (-not $o.program) { die 'This laptop has no WSL.' }; return }
    if ($o.to -notmatch '^((?:[A-Za-z0-9_][^@\s]*)@)?(?:\[([0-9a-fA-F:]+)\]|([A-Za-z0-9_][^:\s]*))(?::(\d+))?$') { die "'$($o.to)' is not an address." 'It looks like you@machine, or you@machine:2222 when SSH has another port.' }
    $o.target = "$($Matches[1])$($Matches[2])$($Matches[3])"; $port = $Matches[4]
    $o.program = program 'ssh.exe' (under $env:SystemRoot 'System32\OpenSSH\ssh.exe'), (under $env:SystemRoot 'Sysnative\OpenSSH\ssh.exe'), (under $env:ProgramFiles 'Git\usr\bin\ssh.exe'), (under $env:LOCALAPPDATA 'Programs\Git\usr\bin\ssh.exe')
    if (-not $o.program) { bringSsh }
    $o.ssh = @('-E', (Join-Path $dir 'ssh.log'), '-i', (Join-Path $dir 'key'), '-o', 'ControlMaster=no', '-o', 'ControlPath=none', '-o', 'RemoteCommand=none', '-o', 'RequestTTY=no', '-o', 'ConnectTimeout=8', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=3')
    if ($port) { $o.ssh += '-p', $port }
  }
  function bringSsh { # part of Windows, but not always there; Windows itself asks for permission to add it
    line '', 'This laptop has no SSH. It is part of Windows and can be added now: Windows asks for permission.', ''
    try { Start-Process $shell -Verb RunAs -Wait -ArgumentList '-NoProfile -Command Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0' } catch { $null = $_ }
    $o.program = under $env:SystemRoot 'System32\OpenSSH\ssh.exe'; if (-not $o.program -or -not (Test-Path -LiteralPath $o.program)) { die 'SSH was not added.' 'Open Settings, search for "optional features", add "OpenSSH Client", then paste the line again.' }
  }
  $quietly = '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes'
  function there([string]$say, $file = '', [string[]]$how = $quietly) { # runs the machine's own ocsr, asking nothing; $null when that fails
    if ($o.to -like 'wsl:*') { $r = run $o.program @('-d', $o.target, '--exec', 'bash', '-lc', "~/.local/bin/ocsr $say") $file }
    else { save (Join-Path $dir 'ssh.log') ''; $r = run $o.program ($o.ssh + $how + @('--', $o.target, "~/.local/bin/ocsr $say")) $file }
    if ($r.err) { [IO.File]::AppendAllText((Join-Path $dir 'ssh.log'), $r.err) }
    if ($r.code -eq 0) { return $r.out }; return $null
  }
  function why($log = 'ssh') { # what ssh said, as a sentence
    $h = $o.target -replace '^.*@', ''; $said = "$(read (Join-Path $dir "$log.log"))"; switch -Regex ($said) {
      'IDENTIFICATION HAS CHANGED' { return "$h is not the machine it was before. If you reinstalled it, run: ssh-keygen -R $h" }
      'Host key verification failed' { return "This laptop does not know $h yet. Connect once with ssh $($o.target) and say yes." }
      'cannot listen to port|local forwarding' { return "Port $($o.near) is taken on this laptop." }
      'Permission denied' { return "$h does not accept this laptop's key any more. Paste the line from ./ocsr laptop again." }
      'Could not resolve' { return "This laptop cannot find $h. Is the VPN connected, and the name right?" }
      'refused' { return "$h is there, but takes no SSH connections." }
      'timed out|No route|unreachable|not responding|Unknown error' { return "$h does not answer. Is the VPN connected, and the machine on?" }
      '\.local/bin/ocsr: ' { return "ocsr is not set up on $h. Log in there and run ./ocsr." }
    }
    return "The connection to $h was lost. $($said -split "`r?`n" | Where-Object { $_ } | Select-Object -Last 1)".Trim()
  }
  function learn([string]$text) { # takes in what the machine said about its desk: name, port, key
    if ($text -notmatch '(?s)(?:^|\n)ocsr-laptop 1\r?\n(.*)') { return $false }
    $said = $Matches[1]; foreach ($k in 'name', 'port', 'key') { if ($said -notmatch "(?m)^$k (\S+)") { return $false }; $o[$k] = $Matches[1] }; $o.name = $o.name -replace '[^A-Za-z0-9._-]', ''; return $true
  }
  function ask([string]$how = '') { if (-not (learn (there "_hello $how"))) { return $false }; put $o.m 'port' $o.port; put $o.m 'key' $o.key; if ($o.to -like 'wsl:*') { $o.near = $o.port; put $o.m 'local' $o.near }; configure; return $true }

  # -- What the machine sent ----------------------------------------------------

  $helper = Join-Path $dir 'helper'; $next = Join-Path $dir 'next'; $sent = Join-Path $dir 'new.tgz'
  function unpack {
    drop $next; $new = "$next.new"; drop $new; $null = New-Item -ItemType Directory -Path $new -Force
    # Windows has tar since 1803. It gets a relative path: it is not good at names outside its own code page.
    $r = run (program 'tar.exe' (under $env:SystemRoot 'System32\tar.exe')) @('-xzf', '../new.tgz') -in $new; drop $sent
    $v = read (Join-Path $new 'version'); if ($r.code -ne 0 -or -not $v) { return $false }; if ($v -ne (read (Join-Path $dir 'version'))) { Move-Item -LiteralPath $new -Destination $next }; return $true
  }
  function settle { # puts it in place, but never under an open window: its page and its extension must be of one kind
    if (-not (Test-Path -LiteralPath $next) -or (window)) { return }
    foreach ($f in 'helper', 'helper-id', 'ocsr.ps1', 'ocsr.ico', 'version') { drop (Join-Path $dir $f); $n = Join-Path $next $f; if (Test-Path -LiteralPath $n) { Move-Item -LiteralPath $n -Destination (Join-Path $dir $f) } }
    drop $next; configure
  }
  function configure { if ($o.key -and (Test-Path -LiteralPath $helper)) { save (Join-Path $helper 'config.json') ('{ "origin": "http://127.0.0.1:' + $o.near + '", "key": "' + $o.key + '" }' + "`n") } }
  function tell($state, $text = '') { # how the tunnel is, for `status` and for the helper's page
    save (Join-Path $dir 'state') "$state $text"; if (Test-Path -LiteralPath $helper) { save (Join-Path $helper 'status.json') ('{ "state": "' + $state + '", "text": "' + ($text -replace '["\\]', '') + '" }' + "`n") }
  }
  function state { ("$(read (Join-Path $dir 'state'))" -split ' ')[0] }
  function reason { "$(read (Join-Path $dir 'state'))" -replace '^\S+ ?', '' }

  # -- The tunnel ----------------------------------------------------------------

  function hold($file) { try { return [IO.File]::Open($file, 'OpenOrCreate', 'ReadWrite', 'None') } catch { return $null } } # nothing when someone else holds it
  function window { # the browser keeps this file open for as long as it runs
    $f = Join-Path (Join-Path $dir 'profile') 'lockfile'; if (-not (Test-Path -LiteralPath $f)) { return $false }; $h = hold $f; if ($h) { $h.Close(); return $false }; return $true
  }
  function keeping { $h = hold (Join-Path $dir 'lock'); if ($h) { $h.Close(); return $false }; return $true }
  function pickPort { # the one this laptop used before, or the same as on the machine, or the next that is free
    if ($o.to -like 'wsl:*') { $o.near = $o.port; put $o.m 'local' $o.near; configure; return }
    $o.near = get $o.m 'local'; foreach ($p in @($(if ($o.near) { $o.near } else { $o.port })) + 4748..4847) {
      # Really taking it finds the ports Windows sets aside too, not only those in use.
      try { $l = New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback), ([int]$p); $l.ExclusiveAddressUse = $true; $l.Start(); $l.Stop(); $o.near = "$p"; put $o.m 'local' $o.near; configure; return } catch { continue }
    }
    die 'This laptop has no free port between 4748 and 4847.'
  }
  function check { # asks the desk through the tunnel, with the version of the helper this laptop has: 0 it answers, 1 not yet, 2 nobody is there, 3 the tunnel is dead
    $t = New-Object Net.Sockets.TcpClient; try { $t.Connect('127.0.0.1', [int]$o.near) } catch { return 1 } finally { $t.Close() }
    $have = read (Join-Path $next 'version'); if (-not $have) { $have = read (Join-Path $dir 'version') }
    $q = [Net.WebRequest]::Create("http://127.0.0.1:$($o.near)/api/system/laptop?have=$have"); $q.Proxy = $null; $q.Timeout = 5000; $q.ReadWriteTimeout = 5000; $q.KeepAlive = $false; $q.Headers['Authorization'] = "Bearer $($o.key)"
    try {
      $a = $q.GetResponse(); try { if ([int]$a.StatusCode -eq 200) { $f = [IO.File]::Create($sent); try { $a.GetResponseStream().CopyTo($f) } finally { $f.Close() }; if (-not (unpack)) { return 1 } } } finally { $a.Close() }; return 0
    } catch {
      $e = $_.Exception; while ($e -and -not ($e -is [Net.WebException])) { $e = $e.InnerException }
      if ($e -and $e.Response) { $code = [int]$e.Response.StatusCode; $e.Response.Close(); if ($code -eq 401) { $null = ask '--still' }; return 0 }
      if ($e -and $e.Status -eq 'Timeout') { return 3 }; return 2
    }
  }
  function keep { # one of these however many windows: holds the tunnel, and leaves when the last window has closed
    $lock = hold (Join-Path $dir 'lock'); if (-not $lock) { return }; $mine = Join-Path $dir 'keeper'; save $mine "$PID"; $k = @{ until = [DateTime]::UtcNow.AddSeconds(90); pause = 1 }; $tunnel = $null
    function wanted { if ((read $mine) -ne "$PID") { return $false }; if ((get $settings 'window') -eq 'everyday' -or (window)) { $k.until = [DateTime]::UtcNow.AddSeconds(10) }; return [DateTime]::UtcNow -lt $k.until }
    try {
      machine; leftovers
      while (wanted) {
        if ((state) -ne 'down') { tell 'connecting' }; $log = Join-Path $dir 'tunnel.log'; save $log ''
        if ($o.to -like 'wsl:*') { $list = '-d', $o.target, '--exec', 'bash', '-lc', '~/.local/bin/ocsr _hold' } # WSL shares its ports; this only keeps it awake
        else { $list = $o.ssh + @('-E', $log) + $quietly + @('-n', '-o', 'ExitOnForwardFailure=yes', '-N', '-L', "127.0.0.1:$($o.near):127.0.0.1:$($o.port)", '--', $o.target) }
        $tunnel = hidden $o.program $list -piped; $null = $tunnel.StandardOutput.ReadToEndAsync(); $null = $tunnel.StandardError.ReadToEndAsync()
        $was = $o.port; $missing = 0; $due = [DateTime]::MinValue; $reason = ''; $asked = $false
        while (-not $tunnel.HasExited -and $was -eq $o.port -and (wanted)) {
          $now = [DateTime]::UtcNow
          if ((state) -eq 'up' -and $now -lt $due) { $null = $tunnel.WaitForExit(1000); if (([DateTime]::UtcNow - $now).TotalSeconds -gt 4) { $due = [DateTime]::MinValue }; continue } # the laptop slept: look at once
          $r = check; $due = [DateTime]::UtcNow.AddSeconds(3)
          if ($r -eq 0) { if ((state) -ne 'up') { tell 'up' }; $k.pause = 1; $missing = 0; $asked = $true }
          elseif ($r -eq 1) { Start-Sleep -Milliseconds 150 }
          elseif ($r -eq 2) { # A desk that is down is started when we get there, and when someone opens it again. One that stops while we are here was stopped on purpose, or is being updated: leave it alone, but look whether it moved to another port.
            $missing++; $due = [DateTime]::MinValue
            if (-not $asked -or (state) -eq 'connecting') { $asked = $true; if (-not (ask)) { $reason = why; break }; continue }
            if ($missing -le 3 -or $missing % 10 -eq 0) { $null = ask '--still' }
            if ($missing -eq 3) { tell 'down' "ocsr is not running on $($o.at). Open it again from its icon to start it." }; Start-Sleep -Milliseconds 1500
          } else { break }
        }
        if (-not (wanted)) { break }
        if ($was -ne $o.port) { finish $tunnel; continue }
        if ($tunnel.HasExited) { $reason = why 'tunnel' } else { finish $tunnel }
        if (-not $reason) { $reason = "$($o.at) does not answer. Is the VPN connected, and the machine on?" }
        if ($reason -like 'Port *') { pickPort; continue }
        if ($reason -match ' key |does not know|not the machine') { $k.pause = 60 } # asking over and over could get this laptop locked out
        tell 'down' $reason; $again = [DateTime]::UtcNow.AddSeconds($k.pause); while ((wanted) -and [DateTime]::UtcNow -lt $again -and (state) -eq 'down') { Start-Sleep -Milliseconds 500 }; if ($k.pause -lt 4) { $k.pause++ }
      }
    } finally { finish $tunnel; tell 'off'; if ((read $mine) -eq "$PID") { drop $mine }; $lock.Close() }
  }
  function finish($process) { if ($process -and -not $process.HasExited) { try { $process.Kill(); $null = $process.WaitForExit(2000) } catch { $null = $_ } } }
  function leftovers { # tunnels of a keeper that was ended by force
    $key = Join-Path $dir 'key'; try { Get-CimInstance Win32_Process -Filter "Name = 'ssh.exe'" | Where-Object { "$($_.CommandLine)".Contains($key) -and $_.CommandLine -like '* -N -L *' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force } } catch { $null = $_ }
  }
  function stopKeeper { drop (Join-Path $dir 'keeper'); foreach ($i in 1..80) { if (-not (keeping)) { break }; Start-Sleep -Milliseconds 100 }; leftovers }

  # -- The window -------------------------------------------------------------------

  function findBrowser { # sets the browser and its kind: brave, edge, chromium, chrome, or the path you chose
    $want = get $settings 'browser'; if ($want -match '[\\/]') { if (-not (Test-Path -LiteralPath $want)) { die "There is no browser at $want." 'Choose another with: ocsr browser auto' }; $o.browser = $want; $o.kind = 'yours'; return $true }
    foreach ($b in @(@('brave', 'brave.exe', 'BraveSoftware\Brave-Browser\Application\brave.exe'), @('edge', 'msedge.exe', 'Microsoft\Edge\Application\msedge.exe'), @('chromium', '', 'Chromium\Application\chrome.exe'), @('chrome', 'chrome.exe', 'Google\Chrome\Application\chrome.exe'))) {
      if ($want -and $want -ne 'auto' -and $want -ne $b[0]) { continue }; $found = @()
      if ($b[1]) { foreach ($root in 'HKCU:', 'HKLM:') { $k = Get-ItemProperty -LiteralPath "$root\Software\Microsoft\Windows\CurrentVersion\App Paths\$($b[1])" -ErrorAction SilentlyContinue; if ($k) { $found += "$($k.'(default)')".Trim('"') } } }
      foreach ($base in $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) { $found += under $base $b[2] }
      if ($b[1]) { $found += program $b[1] }
      foreach ($p in $found) { if ($p -and (Test-Path -LiteralPath $p)) { $o.browser = $p; $o.kind = $b[0]; return $true } }
    }
    return $false
  }
  function launch {
    if (-not (findBrowser)) { die 'ocsr needs Brave, Edge or Chrome, and found none of them.' 'Install Brave from https://brave.com, or name yours: ocsr browser C:\path\to\it.exe' }
    $url = "http://127.0.0.1:$($o.near)/?key=$($o.key)"; $list = @(); if (Test-Path -LiteralPath (Join-Path $helper 'manifest.json')) { $url = "chrome-extension://$(read (Join-Path $dir 'helper-id'))/desk.html" }
    if ((get $settings 'window') -ne 'everyday') {
      $home_ = Join-Path $dir 'profile'; $fresh = @()
      if (-not (Test-Path -LiteralPath $home_)) {
        # What the browser itself leaves there after its welcome. Brave would ask about its statistics; from this window it gets none.
        $null = New-Item -ItemType Directory -Path $home_; [IO.File]::WriteAllText((Join-Path $home_ 'First Run'), ''); [IO.File]::WriteAllText((Join-Path $home_ 'Local State'), '{"brave":{"p3a":{"enabled":false,"notice_acknowledged":true}}}')
        $fresh = @('--start-maximized') # later it opens as it was left
      }
      $list = $fresh + "--user-data-dir=$home_", '--no-first-run', '--no-default-browser-check', '--hide-crash-restore-bubble', "--load-extension=$helper", '--disable-features=DisableLoadExtensionCommandLineSwitch'
    }
    $null = hidden $o.browser ($list + "--app=$url")
  }
  function open {
    machine; settle; if (-not (keeping)) { pickPort; tell 'connecting'; $null = hidden $shell @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $dir 'ocsr.ps1'), '_keep') } elseif ((state) -eq 'down') { tell 'connecting' } # the keeper tries again at once
    # Nearly always the tunnel is up at once, and then a newer helper is in place before the window opens. Otherwise the
    # window does not wait: its own page says what is going on. Without the helper there is no such page.
    $page = Test-Path -LiteralPath (Join-Path $helper 'manifest.json'); $end = [DateTime]::UtcNow.AddSeconds($(if ($page) { 2 } else { 12 }))
    while ([DateTime]::UtcNow -lt $end -and (state) -ne 'up') { if ((state) -eq 'down') { if ($page) { break }; die (reason) }; Start-Sleep -Milliseconds 60 }
    if (-not $page -and (state) -ne 'up') { die "$($o.at) does not answer. Is the VPN connected, and the machine on?" }; settle; launch
  }

  # -- Setting up ---------------------------------------------------------------------

  function add([string]$to) {
    if ($Host.Name -like '*ISE*') { die 'This window cannot ask for a password.' 'Paste the line in PowerShell or Terminal instead.' }
    foreach ($scope in 'MachinePolicy', 'UserPolicy') { if ((Get-ExecutionPolicy -Scope $scope) -in 'AllSigned', 'Restricted') { die 'Your organisation allows only signed scripts on this laptop, so the ocsr icon cannot work.' } }
    if (-not $to) { $to = Read-Host '  How do you reach your machine? (you@machine)' }
    $o.to = "$to".Trim(); $null = New-Item -ItemType Directory -Path (Join-Path $dir 'machines') -Force; reach; $said = $null
    if ($o.to -like 'wsl:*') { $said = there '_hello' }
    else {
      $key = Join-Path $dir 'key'; $me = "ocsr@$([Environment]::MachineName -replace '[^A-Za-z0-9._-]', '')"
      if (-not (Test-Path -LiteralPath $key)) { $r = run (Join-Path (Split-Path $o.program) 'ssh-keygen.exe') @('-q', '-t', 'ed25519', '-N', '', '-C', $me, '-f', $key); if ($r.code -ne 0) { die "Cannot make a key in $dir." $r.err } }
      $hello = "_hello '$(read "$key.pub")'"; $h = $o.target -replace '^.*@', ''; line '', "Connecting to $h."
      # First with the keys this laptop has. If that is not enough ssh asks, once; from then on ocsr's own key is used.
      $said = there $hello -how '-o', 'BatchMode=yes'
      foreach ($try in 1..3) {
        if ($null -ne $said) { break }; if ("$(read (Join-Path $dir 'ssh.log'))" -notmatch 'Permission denied|Host key verification failed') { die (why) }
        line $(if ($try -eq 1) { 'Your password there is needed once. After that ocsr uses a key of its own.' } else { 'That was not accepted. Try again.' })
        save (Join-Path $dir 'ssh.log') ''; $list = $o.ssh + @('-o', 'NumberOfPasswordPrompts=1', '--', $o.target, "~/.local/bin/ocsr $hello"); $answer = & $o.program @list; if ($LASTEXITCODE -eq 0) { $said = $answer -join "`n" }
      }
      if ($null -eq $said) { if ("$(read (Join-Path $dir 'ssh.log'))" -match 'Permission denied') { die "$h did not accept the password." "Check the name before the @, and that you can log in with: ssh $($o.target)" }; die (why) }
    }
    if (-not (learn $said)) { die (why) 'If ocsr is not on that machine yet, set it up there first: ./ocsr' }
    # The same desk under a new address keeps its name; another machine with the same name gets a number.
    $o.at = $o.name; $n = 2; while ($true) { $o.m = Join-Path (Join-Path $dir 'machines') $o.at; if (-not (Test-Path -LiteralPath $o.m) -or (get $o.m 'key') -eq $o.key -or (get $o.m 'to') -eq $o.to) { break }; $o.at = "$($o.name)-$n"; $n++ }
    if (keeping) { stopKeeper }
    if ($null -eq (there '_bundle' $sent) -or -not (unpack)) { die "$($o.name) let you in, but not ocsr's own key." (why) }
    put $o.m 'to' $o.to; put $o.m 'port' $o.port; put $o.m 'key' $o.key; put $settings 'use' $o.at; pickPort
    configure; settle # an open window follows the new settings by itself; a newer helper waits for it to close
    foreach ($place in 'Programs', 'Desktop') { shortcut ([Environment]::GetFolderPath($place)) }
    $command = commandFile; if ($command) { [IO.File]::WriteAllText($command, "@powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"%LOCALAPPDATA%\ocsr\ocsr.ps1`" %* & exit /b`r`n") } # on one line, as `ocsr uninstall` deletes it while it runs
    Write-Host ''; Write-Host '  ocsr is ready.' -ForegroundColor Green; line '', 'It is in the Start menu and on the desktop, as ocsr. Opening it now.', "In a terminal: $(if ($command) { 'ocsr help' } else { "& '$(Join-Path $dir 'ocsr.ps1')' help" })", ''
    if ((findBrowser) -and $o.kind -eq 'chrome') { byHand } else { open }
  }
  function commandFile { under $env:LOCALAPPDATA 'Microsoft\WindowsApps' | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { Join-Path $_ 'ocsr.cmd' } } # a folder on every user's PATH
  function shortcut($folder) { # every path in it is written with a variable: the format has trouble with letters outside the laptop's code page
    if (-not $folder) { return }; $file = Join-Path $folder 'ocsr.lnk'; $made = $file
    foreach ($try in $file, (under $env:ProgramData 'ocsr.lnk')) {
      if (-not $try) { continue }
      try {
        $s = (New-Object -ComObject WScript.Shell).CreateShortcut($try); $s.TargetPath = $shell; $s.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command `"& (Join-Path `$env:LOCALAPPDATA 'ocsr\ocsr.ps1') _open`""
        $s.IconLocation = '%LOCALAPPDATA%\ocsr\ocsr.ico'; $s.WorkingDirectory = '%USERPROFILE%'; $s.Description = 'Your learning desk'; $s.WindowStyle = 7; $s.Save(); $made = $try; break
      } catch { $made = '' }
    }
    if (-not $made) { line "The icon could not be put in $folder." } elseif ($made -ne $file) { Move-Item -LiteralPath $made -Destination $file -Force }
  }
  function byHand { # Google's own Chrome takes extensions only from someone clicking; so does the browser you use every day
    put $settings 'window' 'everyday'; $page = if ($o.kind -in 'brave', 'edge') { $o.kind } else { 'chrome' }; try { Set-Clipboard $helper } catch { $null = $_ }
    line '', 'The helper has to be loaded once, by hand:', '', "1  In the browser, open $($page)://extensions and turn on Developer mode, at the top right.", '2  Press Load unpacked.', "3  Paste this folder and press Select Folder: $helper", '', 'Then open ocsr from its icon.', ''
  }
  function choose([string]$want) {
    if (-not $want) { $null = findBrowser; Write-Host ''; row 'Browser' "$(if ($b = get $settings 'browser') { $b } else { 'auto' }): $(if ($o.browser) { $o.browser } else { 'none found' })"; row 'Window' $(if ((get $settings 'window') -eq 'everyday') { 'in the browser you use every day' } else { 'its own, apart from your browser' }); line '', 'Change it with ocsr browser auto, brave, edge, chromium, chrome, C:\a\path, everyday or own.', ''; return }
    if ($want -eq 'everyday') { $null = findBrowser; byHand; return }
    if ($want -eq 'own') { $null = findBrowser; if ($o.kind -eq 'chrome') { die 'Chrome cannot load the helper by itself, so it has no window of its own.' 'Choose another first, for example: ocsr browser brave' }; put $settings 'window' 'own'; line '', 'ocsr opens in a window of its own again.', ''; return }
    if ($want -notin 'auto', 'brave', 'edge', 'chromium', 'chrome' -and $want -notmatch '[\\/]') { die "ocsr does not know the browser '$want'." 'Give its path instead: ocsr browser C:\path\to\it.exe' }
    $before = get $settings 'browser'; put $settings 'browser' $want; if (-not (findBrowser)) { put $settings 'browser' $before; die "$want is not installed here." 'What there is: ocsr browser' }; line '', "ocsr now opens with $($o.browser).", ''; if ($o.kind -eq 'chrome') { byHand }
  }
  function use([string]$name) {
    $all = Join-Path $dir 'machines'; if (-not $name) { Write-Host ''; Get-ChildItem -LiteralPath $all -File -ErrorAction SilentlyContinue | ForEach-Object { line "$($_.Name)  $(get $_.FullName 'to')$(if ($_.Name -eq (get $settings 'use')) { '  in use' })" }; line '', 'Switch with ocsr use NAME. Another machine: ocsr add you@machine', ''; return }
    if (-not (Test-Path -LiteralPath (Join-Path $all $name))) { die "No machine called $name." 'What there is: ocsr use' }; stopKeeper; put $settings 'use' $name; machine; drop (Join-Path $dir 'version'); pickPort; line '', "ocsr now opens $name.$(if (window) { ' Close the open window first.' })", ''
  }
  function forget([string]$name) {
    $file = Join-Path (Join-Path $dir 'machines') $name; if (-not $name -or -not (Test-Path -LiteralPath $file)) { die 'Which machine?' 'What there is: ocsr use' }
    $o.at = $name; $o.m = $file; $o.to = get $file 'to'; if ($name -eq (get $settings 'use')) { stopKeeper; put $settings 'use' '' }
    if ($o.to -notlike 'wsl:*') { reach; $pub = "$(read (Join-Path $dir 'key.pub'))" -split ' '; if ($null -eq (there "_forget '$($pub[1])'")) { line "$name could not be reached. To take this laptop's key off it, run there: ocsr laptop remove $($pub[2] -replace '^ocsr@', '')" } }; drop $file; line "This laptop has forgotten $name."
  }
  function status {
    machine; settle; $null = findBrowser; Write-Host ''; row 'Machine' "$($o.at), $($o.to)"
    switch ("$(if (keeping) { state })") { 'up' { row 'Tunnel' "up, http://127.0.0.1:$($o.near)" 'Green' } 'connecting' { row 'Tunnel' 'connecting' } 'down' { row 'Tunnel' (reason) 'Red' } default { row 'Tunnel' 'closed; it opens with the desk' } }
    row 'Browser' $(if ($o.browser) { $o.browser } else { 'none found' }); row 'Helper' "$(read (Join-Path $dir 'version'))$(if (Test-Path -LiteralPath $next) { ', a newer one is in place when you next open the desk' })"; row 'Folder' $dir; Write-Host ''
  }
  function uninstall {
    if (window) { die 'ocsr is open. Close its window first.' }; stopKeeper; Get-ChildItem -LiteralPath (Join-Path $dir 'machines') -File -ErrorAction SilentlyContinue | ForEach-Object { forget $_.Name }
    foreach ($place in 'Programs', 'Desktop') { $f = [Environment]::GetFolderPath($place); if ($f) { drop (Join-Path $f 'ocsr.lnk') } }
    line '', 'ocsr is off this laptop. Your work is on the machine, untouched.', ''; drop $dir; $command = commandFile; if ($command) { drop $command } # last: this very file runs from it
  }
  function usage {
    line '', 'ocsr on this laptop', '', 'ocsr                open the desk, as its icon does', 'ocsr status         which machine, and whether the tunnel is up', 'ocsr stop           close the tunnel', 'ocsr use [NAME]     switch between machines', 'ocsr add ADDRESS    another machine: you@machine, or you@machine:2222',
      'ocsr forget NAME    drop a machine', 'ocsr browser        which browser, and in a window of its own or not', 'ocsr uninstall      take ocsr off this laptop', ''
  }

  # Pasted, the address is in $ocsr. From the icon or a terminal there are words.
  $words = @($args); $what = if ($words.Count) { "$($words[0])" } elseif ($PSCommandPath) { 'open' } else { 'add' }; $with = if ($words.Count -gt 1) { "$($words[1])" } elseif ($what -eq 'add') { "$ocsr" } else { '' }; $code = 0
  try {
    switch ($what) {
      'open' { open } '_open' { $o.icon = $true; open } '_keep' { keep } 'add' { add $with } 'use' { use $with } 'forget' { forget $with; Write-Host '' } 'stop' { stopKeeper; line '', 'The tunnel is closed.', '' } 'status' { status } 'browser' { choose $with } 'uninstall' { uninstall }
      { $_ -in 'help', '-h', '--help', '/?' } { usage } default { die "There is no '$what'." 'What there is: ocsr help' }
    }
  } catch {
    $code = 1; $e = $_.Exception; $todo = $e.Data['ocsr']; if ($null -eq $todo) { $todo = @("This should not happen. Line $($_.InvocationInfo.ScriptLineNumber) of ocsr.ps1.") }
    if ($o.icon) { $null = (New-Object -ComObject WScript.Shell).Popup((@($e.Message) + $todo) -join "`n", 0, 'ocsr', 48) } else { Write-Host ''; Write-Host "  $($e.Message)" -ForegroundColor Red; line (@($todo) + '') }
  }
  if ($PSCommandPath) { exit $code }
} @args
